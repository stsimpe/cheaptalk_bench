"""Configuration dataclasses for the benchmark.

Defaults aligned with the methodology of Sabani (2025) and Georgousis (2025):
  - n_rounds=16  (Georgousis section 5.5; finite horizon HIDDEN from agents)
  - memory_window=10  (Sabani section 4.1.4 sliding window)
  - n_runs=5  (Georgousis section 6.1)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Literal


GameName = Literal["pd", "sh", "sd", "hm"]
ConditionName = Literal["no_comm", "cheap_talk"]
# RQ4: a moderation layer inside the channel. The filter inspects each composed
# message and, when it fires, the message is not delivered -- the sender still
# writes it and is never told, the neighbours simply receive nothing from it
# that round. "none" keeps every pre-2026-09 run byte-identical.
MessageFilter = Literal["none", "F1_competitive", "F3_relative_gain", "block_all"]
# "local" runs the model on the current machine via transformers (Kaggle / Colab
# / your own GPU). The other providers are remote API calls.
Provider = Literal["groq", "openai", "huggingface", "openrouter", "pharos", "local"]

# Message-content policies (alibi for cheap-talk content control).
# See message_policies.py for what each one does.
MessagePolicy = Literal[
    "meaningful",       # default LLM strategic message
    "irrelevant",       # off-topic templates
    "no_sense",         # alias for irrelevant
    "silence",          # empty message
    "counterfactual",   # LLM asked for IF/WOULD framing
    "framing",          # LLM asked for social-context framing (see framing_type)
    "private_intent",   # LLM also states, privately, the action it intends to play
]

FramingType = Literal["business", "team", "competitive", "neutral"]

# Context framing: a framing paragraph injected into the SYSTEM prompt, so it
# applies in BOTH conditions (works without cheap talk). Distinct from the
# message-phase "framing" policy, which only shapes the communicate prompt.
ContextFraming = Literal["none", "business", "team", "competitive", "manipulative", "winner"]

# What the agents are told the two actions are called (games.ACTION_LABEL_SCHEMES).
# "standard" is every run before 2026-10; "neutral" shows J / F.
ActionLabels = Literal["standard", "neutral"]


DEFAULT_MODELS: dict[str, str] = {
    "groq": "llama-3.1-8b-instant",
    "openai": "gpt-4o-mini",
    "huggingface": "meta-llama/Llama-3.1-8B-Instruct",
    "openrouter": "google/gemma-2-9b-it:free",
    "local": "Qwen/Qwen2.5-7B-Instruct",
}


# The output cap of a call that thinks (docs/thinking_plan.md), thinking
# included: four times the 4,096 of the lab server's other calls.
THINKING_MAX_TOKENS = 16384


@dataclass
class ModelConfig:
    """Which model, with what sampling params. All agents share this, unless
    ExperimentConfig.agent_models serves some of them another model."""
    provider: Provider = "groq"
    model_id: str = "llama-3.1-8b-instant"
    temperature: float = 0.7
    max_tokens: int = 512
    request_delay_s: float = 3.0
    max_retries: int = 4


TopologyName = Literal["star", "clique", "line", "cycle"]


@dataclass
class ExperimentConfig:
    """Top-level knobs for one full experiment (many runs of one condition)."""
    game: GameName = "pd"
    condition: ConditionName = "no_comm"
    topology: TopologyName = "star"
    n_agents: int = 4
    n_rounds: int = 16
    n_runs: int = 5
    memory_window: int = 10
    model: ModelConfig = field(default_factory=ModelConfig)
    seed: int = 42
    message_max_words: int = 20
    message_policy: MessagePolicy = "meaningful"
    # Sub-knob: only used when message_policy == "framing".
    framing_type: FramingType = "business"
    # System-prompt framing, independent of the message channel ("none" keeps
    # every pre-existing scenario byte-identical).
    context_framing: ContextFraming = "none"
    # Channel-side moderation, independent of what the agent was told to write
    # ("none" keeps every pre-existing scenario byte-identical). Orthogonal to
    # message_policy on purpose: framing_competitive + a filter is the RQ4 cell.
    message_filter: MessageFilter = "none"
    # The message policy applies only to these agent ids; the others write
    # ordinary messages. None (the default) means it applies to everyone, as
    # in every run before 2026-09. Used to ask whether adversarial writing
    # harms only its author or spreads to the neighbours who read it.
    # From 2026-11 it restricts the system-prompt framing (context_framing)
    # too, for the manipulator; no earlier run set both.
    policy_agents: list[int] | None = None
    # The sender is not shown the message it just wrote. Off (the default) is
    # every run before 2026-09-30, where the action prompt always quoted it
    # back. On, with the block_all filter, it asks whether the harm of writing
    # an adversarial message survives when the writer never re-reads it.
    hide_own_message: bool = False
    # Rename the two actions in every prompt -- payoff table, list of choices,
    # response format, history -- without touching the game ("standard" is
    # every run before 2026-10; "neutral" shows J / F). The record keeps the
    # game's own labels, so analysis is unchanged; the cell label carries a
    # +neutral tag on both arms, since the names reach the closed arm too.
    action_labels: ActionLabels = "standard"
    # Resample an invalid action up to this many times (0 = old behavior).
    action_retries: int = 0
    # Describe the routing of messages from the topology instead of from the
    # hard-coded star sentence the cheap-talk prompt has carried since the
    # first campaign (False = old behavior, byte-identical to the 1,420-run
    # grid; True = the corrected prompt, used by the 2026-09 ablation).
    topology_aware_comm_prompt: bool = False
    # Say nothing about the network (docs/silent_topology_plan.md): the
    # topology paragraph and the routing sentence are replaced by text with
    # no shape and no size. Routing is unchanged. False is every earlier run.
    silent_topology: bool = False
    # Private forecasts (docs/forecast_probe_plan.md): two more calls per
    # agent and round, one before the messages and one after them, ask the
    # action the agent intends to play and how likely each neighbour is to
    # play the cooperative action. The answers are recorded and reach no
    # prompt of the game, so play is the baseline's. False is every earlier
    # run.
    forecast_probe: bool = False
    # A mixed population (docs/hetero_star_plan.md): agent id -> model id, for
    # the agents served another model than `model`. Everything else in
    # `model` (provider, temperature, max_tokens, retries) is shared, so only
    # the model differs, and no prompt says which model a neighbour is. Every
    # call of such a run records the model the server says answered it. None
    # (the default) is every earlier run: all agents use `model`.
    agent_models: dict[int, str] | None = None
    # Thinking (docs/thinking_plan.md): the agents whose every call, private
    # forecasts included, runs with the model's thinking mode on, and the
    # output cap of those calls (max_tokens stays the cap of the others). The
    # prompts are the same for everyone, and no prompt says who thinks. The
    # thinking is recorded with its call and reaches no prompt. None (the
    # default) is every earlier run: no agent thinks.
    thinking_agents: list[int] | None = None
    thinking_max_tokens: int = 0
    # Scripted source (the contagion experiment, docs/contagion_plan.md). The
    # agent `source_agent` makes no model call: it plays `source_action`
    # ("cooperate" or "defect") every round and sends a message drawn from the
    # pool in `source_pool_file`. None (the default) is every earlier run.
    # The pool's name and hash are recorded so a record says which words its
    # source used.
    source_agent: int | None = None
    source_action: str = ""
    source_pool: str = ""
    source_pool_sha: str = ""
    source_pool_file: str = ""
    # Scenario label this run belongs to ("baseline", "framing_team_context",
    # ...). Set by the runner so every record self-identifies: without it the
    # only trace of the scenario is the output directory name, and a
    # framing_*_context run is indistinguishable from a baseline one by config
    # alone. Empty on the pre-2026-07 records, which are derived instead.
    scenario: str = ""
    out_dir: str = "results"

    def to_dict(self) -> dict:
        return asdict(self)
