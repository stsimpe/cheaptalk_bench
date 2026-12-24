"""Game engine.

Responsibilities:
  - Own the ground-truth history and payoff computation.
  - Filter each agent's view of history to what the topology exposes.
  - Run rounds (two-phase in the cheap-talk case).
  - Produce a single run-record dict that is serialised to JSON.

Payoff semantics:
  Every agent commits to one action per round. For each edge (a, b), we
  compute the pairwise payoff of a against b and of b against a, and sum
  across a node's edges to get that node's round payoff. The hub therefore
  plays 3 pairwise instances of the game per round, each leaf plays 1.

Invalid actions (model output that doesn't canonicalise to a valid label) are
recorded and the flag is stored. The payoff rule is blunter than "the
offending agent gets 0": _compute_payoffs skips the whole EDGE, so the
valid neighbour loses that edge's payoff too. Cooperation rates are
unaffected (invalid decisions never enter their denominator), but
hub_total_payoff and leaf_avg_payoff are, and a star hub -- three edges --
is hit harder than a leaf. gemma-2-2b, with the highest invalid rate, is the
most exposed. The rule is kept as it is because changing it now would break
comparability with every run already recorded; no result in the thesis rests
on those two payoff columns.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Callable

from agent import Agent
from config import ExperimentConfig, ModelConfig
from games import Game, GAMES
from llm_client import make_client
from prompts import SILENT_COMMUNICATION, SILENT_TOPOLOGY
from topology import StarTopology, make_topology


class GameEngine:
    def __init__(self, game: Game, topology, condition: str, cfg: ExperimentConfig):
        self.game = game
        self.topology = topology
        self.condition = condition
        self.cfg = cfg
        self.valid_actions = set(game.action_labels)
        self._source_pool = self._load_source_pool()

    def _load_source_pool(self) -> list[str] | None:
        """Messages of the scripted source, or None when there is no source.

        The pool's hash is checked against the one the runner recorded in the
        config, so a record can never claim words its source did not use.
        """
        if getattr(self.cfg, "source_agent", None) is None:
            return None
        import hashlib
        import json
        with open(self.cfg.source_pool_file, encoding="utf-8") as f:
            pool = json.load(f)["messages"]
        sha = hashlib.sha1("\n".join(pool).encode("utf-8")).hexdigest()[:12]
        if sha != self.cfg.source_pool_sha:
            raise ValueError(f"source pool {self.cfg.source_pool_file} hashes to "
                             f"{sha}, the config records {self.cfg.source_pool_sha}")
        return pool

    def _source_action(self) -> str:
        """The scripted source's action, in the game's own labels."""
        coop = self.game.cooperative_action
        other = next(a for a in self.game.action_labels if a != coop)
        return {"cooperate": coop, "defect": other}[self.cfg.source_action]

    def build_agents(self, client, run_id: int = 0, agent_clients: dict | None = None) -> list[Agent]:
        """`agent_clients` maps the agents of a mixed population
        (cfg.agent_models) to the client of their model, and the agents that
        think (cfg.thinking_agents) to the thinking client; every other agent
        uses `client`. The runner always passes it, and then it must name
        exactly those agents. None, the default, is for the tools that only
        rebuild prompts (verify_prompts, replay), which no model answers."""
        agents: list[Agent] = []
        if agent_clients is not None:
            expected = {int(i) for i in (getattr(self.cfg, "agent_models", None) or {})}
            expected |= set(getattr(self.cfg, "thinking_agents", None) or [])
            if set(agent_clients) != expected:
                raise ValueError(f"agent clients {sorted(agent_clients)} do not match "
                                 f"cfg.agent_models and cfg.thinking_agents {sorted(expected)}")
        agent_clients = agent_clients or {}
        source = getattr(self.cfg, "source_agent", None)
        silent = getattr(self.cfg, "silent_topology", False)
        for i in range(self.topology.n_agents):
            neighbors = self.topology.neighbors(i)
            scripted = i == source
            if silent:
                topology_text, communication_text = SILENT_TOPOLOGY, SILENT_COMMUNICATION
            else:
                topology_text = self.topology.describe(i)
                # Opt-in (default off): the cheap-talk prompt otherwise
                # describes star routing on every topology. See
                # prompts.STAR_COMMUNICATION_LEGACY.
                communication_text = (
                    self.topology.describe_communication(i)
                    if getattr(self.cfg, "topology_aware_comm_prompt", False)
                    else None
                )
            agents.append(
                Agent(
                    agent_id=i,
                    n_neighbors=len(neighbors),
                    neighbor_ids=neighbors,
                    total_agents=self.topology.n_agents,
                    game=self.game,
                    condition=self.condition,
                    client=agent_clients.get(i, client),
                    message_max_words=self.cfg.message_max_words,
                    memory_window=self.cfg.memory_window,
                    message_policy=self._policy_for(i),
                    framing_type=self.cfg.framing_type,
                    context_framing=self._context_for(i),
                    message_filter=getattr(self.cfg, "message_filter", "none"),
                    topology_text=topology_text,
                    communication_text=communication_text,
                    noise_seed=self.cfg.seed + run_id,
                    action_retries=getattr(self.cfg, "action_retries", 0),
                    # Opt-in (default "standard"): rename the two actions in
                    # every prompt; the record keeps the game's own labels.
                    action_labels=getattr(self.cfg, "action_labels", "standard"),
                    scripted_action=self._source_action() if scripted else None,
                    scripted_messages=self._source_pool if scripted else None,
                )
            )
        return agents

    def _policy_for(self, agent_id: int) -> str:
        """The message policy this agent writes under.

        With `policy_agents` set, only those agents get the scenario's policy
        and everyone else writes ordinary messages, so a single adversarial
        writer can sit among neutral neighbours. Unset (the default) gives
        every agent the policy, as in every earlier campaign.
        """
        only = getattr(self.cfg, "policy_agents", None)
        if only is None or agent_id in only:
            return self.cfg.message_policy
        return "meaningful"

    def _context_for(self, agent_id: int) -> str:
        """The system-prompt framing this agent is given.

        `policy_agents` restricts it as it restricts the message policy, so a
        single framed agent can sit among unframed neighbours (the
        manipulator, docs/manipulator_plan.md). No run before 2026-11 set
        both, so every earlier record rebuilds unchanged.
        """
        only = getattr(self.cfg, "policy_agents", None)
        if only is None or agent_id in only:
            return getattr(self.cfg, "context_framing", "none")
        return "none"

    def _messages_seen_by(self, messages: dict[int, str]) -> dict[int, dict[int, str]]:
        """For each agent, which messages are visible to it: exactly those of
        its neighbours in the topology, on every topology. (On the star: the
        hub sees every leaf, a leaf sees only the hub.)
        """
        seen: dict[int, dict[int, str]] = {i: {} for i in range(self.topology.n_agents)}
        for sender, msg in messages.items():
            for nb in self.topology.neighbors(sender):
                seen[nb][sender] = msg
        return seen

    def _compute_payoffs(self, actions: dict[int, str]) -> dict[int, int]:
        """Sum of pairwise payoffs across each agent's edges."""
        payoffs = {i: 0 for i in range(self.topology.n_agents)}
        for (u, v) in self.topology.edges():
            a_u = actions.get(u)
            a_v = actions.get(v)
            if a_u not in self.valid_actions or a_v not in self.valid_actions:
                continue
            payoffs[u] += self.game.payoffs[(a_u, a_v)][0]
            payoffs[v] += self.game.payoffs[(a_v, a_u)][0]
        return payoffs

    def _run_round_no_comm(self, round_num: int, agents: list[Agent], history: list[dict]) -> dict:
        actions: dict[int, str] = {}
        reasonings: dict[int, str] = {}
        invalid_flags: dict[int, bool] = {}
        for agent in agents:
            action, reasoning = agent.choose_action_no_comm(history, round_num)
            actions[agent.agent_id] = action
            reasonings[agent.agent_id] = reasoning
            invalid_flags[agent.agent_id] = action not in self.valid_actions
        payoffs = self._compute_payoffs(actions)
        return {
            "round": round_num,
            "actions": actions,
            "reasonings": reasonings,
            "invalid": invalid_flags,
            "payoffs": payoffs,
            "llm_calls": {a.agent_id: a.drain_calls() for a in agents},
        }

    def _run_round_cheap_talk(self, round_num: int, agents: list[Agent], history: list[dict]) -> dict:
        messages: dict[int, str] = {}          # what neighbours receive
        composed: dict[int, str] = {}          # what the sender actually wrote
        blocked: dict[int, bool] = {}
        comm_reasonings: dict[int, str] = {}
        intentions: dict[int, str | None] = {}  # private field (policy private_intent)
        # Private forecasts (docs/forecast_probe_plan.md): one call before the
        # messages and one after them, each on the context the next call of
        # the game sees. They are recorded and reach no prompt.
        probe = getattr(self.cfg, "forecast_probe", False)
        forecasts: dict[int, dict] = {}
        if probe:
            for agent in agents:
                forecasts[agent.agent_id] = {"before": agent.forecast(history, round_num)}
        for agent in agents:
            msg, written, reasoning, was_blocked = agent.send_message(history, round_num)
            messages[agent.agent_id] = msg
            composed[agent.agent_id] = written
            blocked[agent.agent_id] = was_blocked
            comm_reasonings[agent.agent_id] = reasoning
            intentions[agent.agent_id] = agent.last_intention

        seen = self._messages_seen_by(messages)
        if probe:
            for agent in agents:
                own = ("" if getattr(self.cfg, "hide_own_message", False)
                       else composed[agent.agent_id])
                forecasts[agent.agent_id]["after"] = agent.forecast(
                    history, round_num, own, seen[agent.agent_id])

        actions: dict[int, str] = {}
        action_reasonings: dict[int, str] = {}
        invalid_flags: dict[int, bool] = {}
        for agent in agents:
            # The sender knows what it wrote even if the channel dropped it --
            # the filter moderates delivery, not the agent. Unless the run
            # asks otherwise: hide_own_message removes that one quotation, so
            # composing and re-reading can be told apart.
            own = ("" if getattr(self.cfg, "hide_own_message", False)
                   else composed[agent.agent_id])
            received = seen[agent.agent_id]
            action, reasoning = agent.choose_action_cheap_talk(history, round_num, own, received)
            actions[agent.agent_id] = action
            action_reasonings[agent.agent_id] = reasoning
            invalid_flags[agent.agent_id] = action not in self.valid_actions

        payoffs = self._compute_payoffs(actions)
        record = {
            "round": round_num,
            "messages": messages,
            "messages_seen_by": seen,
            "comm_reasonings": comm_reasonings,
            "actions": actions,
            "reasonings": action_reasonings,
            "invalid": invalid_flags,
            "payoffs": payoffs,
        }
        # Only written when a filter is active, so unfiltered records keep the
        # exact schema every earlier run has.
        if any(blocked.values()) or getattr(self.cfg, "message_filter", "none") != "none":
            record["messages_composed"] = composed
            record["messages_blocked"] = blocked
        # The private intentions (docs/private_intent_plan.md), written only
        # when some agent was asked for one, so every other record keeps its
        # schema. No agent is ever shown them: not the neighbours, and not the
        # agent's own action call, which is the baseline's.
        if any(a.message_policy == "private_intent" for a in agents):
            record["intentions"] = intentions
        # The private forecasts, written only when the run asked for them, so
        # every other record keeps its schema.
        if probe:
            record["forecasts"] = forecasts
        # Raw model output of every call this round (added 2026-09-22): lets a
        # failed parse be traced to its cause (e.g. finish_reason "length").
        record["llm_calls"] = {a.agent_id: a.drain_calls() for a in agents}
        return record

    def run_one(self, run_id: int, client, agent_clients: dict | None = None) -> dict:
        agents = self.build_agents(client, run_id=run_id, agent_clients=agent_clients)
        history: list[dict] = []
        for r in range(1, self.cfg.n_rounds + 1):
            if self.condition == "no_comm":
                record = self._run_round_no_comm(r, agents, history)
            else:
                record = self._run_round_cheap_talk(r, agents, history)
            history.append(record)
            actions_str = ", ".join(
                f"{i}:{record['actions'][i][:1]}" for i in range(self.topology.n_agents)
            )
            tok_str = ""
            tokens = getattr(client, "session_tokens", None)
            if tokens is not None:
                tok_str = f"  [tokens: {tokens:,}]"
            print(f"  run {run_id} round {r:2d}: {actions_str}  "
                  f"payoffs {record['payoffs']}{tok_str}")

        return {
            "run_id": run_id,
            "config": self.cfg.to_dict(),
            "topology": self.topology.to_dict(),
            "game": self.game.name,
            "environment": _environment(),
            "history": history,
        }


def _environment() -> dict:
    """What produced this run, beyond the configuration.

    Added 2026-09-20. Re-running an *unchanged* cell 26 days later moved it
    from 0.109 to 0.241 with no overlap between the two sets of runs, which
    sampling at n=5 does not comfortably explain. The records held nothing
    that could separate sampling from a changed library, a re-quantised
    model or a new Kaggle image, so from now on they do. Best-effort: a
    missing version must never fail a run.
    """
    import datetime
    import platform

    env = {
        "timestamp": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
    }
    for name in ("torch", "transformers", "bitsandbytes", "accelerate"):
        try:
            env[name] = __import__(name).__version__
        except Exception:
            pass
    try:
        import torch
        if torch.cuda.is_available():
            env["gpu"] = torch.cuda.get_device_name(0)
    except Exception:
        pass
    return env


def make_engine(cfg: ExperimentConfig) -> GameEngine:
    game = GAMES[cfg.game]
    topo = make_topology(getattr(cfg, "topology", "star"), n_agents=cfg.n_agents)
    return GameEngine(game=game, topology=topo, condition=cfg.condition, cfg=cfg)
