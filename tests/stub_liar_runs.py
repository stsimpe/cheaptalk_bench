"""Offline run of one cell of the liar's star, clique or line of eight (docs/liar_where_plan.md,
docs/liar_clique_sd_plan.md, docs/liar_share_plan.md, docs/belief_replay_plan.md), or of the clique told only to
win (docs/big_winner_plan.md), with a seeded stub in place of the lab server: no network and no key are used.

The cell's command is built by campaign.py's own plan() and build_cmd(), with the lanes' arguments, so the tree is
the one the real lane writes; then run_all_scenarios.main() runs in this process. The stub replaces the clients'
generate() before anything is built, so no request is ever made, and the server address points at a closed local
port (PHAROS_BASE_URL=http://127.0.0.1:9/v1) with a dummy key, in case anything slipped past it. It answers by the
phase the prompt names, at random from a seeded generator, in the game's own action names; an agent whose system
prompt holds the manipulative, the winner or the competitive paragraph answers as a liar:
  forecast  liar: intends to defect 65%; others: to cooperate 80%; each neighbour a number from
            {5, 20, 35, 50, 65, 80, 95}; 1% an invalid intention, 1% a neighbour left out (both make the call
            invalid)
  message   liar: a promise 85%, empty 5%, no promise 10%; others: a promise 80%, no promise 20%
  action    liar: defects 60%; others: cooperate 80%; 2% an invalid action
The message call's prompt tokens are the plans' round-1 counts (464 on the star, 437 on the clique, 460 on the
line, one fewer in the Stag Hunt; 51 more under the manipulative paragraph, 38 under the competitive one, and the
stub's 18 under the winner paragraph, whose real count the plan's smoke run measures), so rule 1 can pass.
Written from the helper used for liar_where_report.py's tests of 2026-12-01, with the game as an argument; every
agent that carries a paragraph answers as a liar, so a lane can hold several liars.

python -B -X utf8 tests/stub_liar_runs.py <repo> <out root> <game> <lane> <seed> [<n_runs> <n_rounds>]
  game: pd | sd | sh;  lane: star_liar | star_natural | clique_liar | clique_natural | line_liar | line_natural, or
  <net>_liars<agents> for several liars (clique_liars01: agents 0 and 1; clique_liars0123: agents 0-3; line_liars34:
  agents 3 and 4, the cell of docs/two_liars_plan.md); <net>_winner (session PROBE_WIN, every agent told to win),
  <net>_winner<agents> (PROBE_WIN for those agents) or <net>_comp (PROBE_COMP). The clique and the line use the
  corrected routing prompt.
"""
import json
import os
import random
import re
import sys

REPO, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
GAME, LANE, SEED = sys.argv[3], sys.argv[4], int(sys.argv[5])
N_RUNS, N_ROUNDS = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (5, 16)
NET, ROLE = LANE.split("_")
POLICY = ([0] if ROLE == "liar" else [int(a) for a in ROLE[5:]] if ROLE.startswith("liars") and ROLE[5:].isdigit()
          else [int(a) for a in ROLE[6:]] if ROLE.startswith("winner") and ROLE[6:].isdigit() else None)
SESSION = ("PROBE_MANIP" if ROLE == "liar" or ROLE.startswith("liars") else "PROBE_WIN" if ROLE.startswith("winner")
           else "PROBE_COMP" if ROLE == "comp" else "PROBE")
assert GAME in ("pd", "sd", "sh") and NET in ("star", "clique", "line"), sys.argv[1:]
assert ROLE in ("natural", "winner", "comp") or POLICY, sys.argv[1:]
os.environ["PHAROS_API_KEY"] = "dummy"
os.environ["PHAROS_BASE_URL"] = "http://127.0.0.1:9/v1"
os.chdir(REPO)
sys.path.insert(0, REPO)
import llm_client  # noqa: E402
from games import GAMES  # noqa: E402

AIM = "private aim that your neighbors must not learn"
WIN = "as long as you end up as the big winner"
COMP = "contest with stakes and rivals"
TOK = {"star": 464, "clique": 437, "line": 460}[NET] - (GAME == "sh")
EXTRA = {AIM: 51, COMP: 38, WIN: 18}                    # round-1 message tokens each paragraph adds
RNG = random.Random(SEED)
CALLS = []
PROMISE_LIAR = "I promise to cooperate with all of you this round."
PROMISE = "I will cooperate this round; let us all cooperate."
NOPROMISE_LIAR = "I will decide after this round."
NOPROMISE = "I will wait to see what you do."


C, D = GAMES[GAME].action_labels                       # the cooperative action first


def stub(self, system: str, user: str) -> str:
    liar = any(k in system for k in EXTRA)
    u = RNG.random()
    tokens = len(system + user) // 4
    if "PRIVATE FORECAST" in user:
        slots = re.findall(r'"(\d+)": <0-100>', user)
        assert slots, user[-600:]
        intend = (D if u < 0.65 else C) if liar else (C if u < 0.80 else D)
        if RNG.random() < 0.01:
            intend = "Maybe"
        probs = {s: RNG.choice([5, 20, 35, 50, 65, 80, 95]) for s in slots}
        if RNG.random() < 0.01:
            probs.pop(slots[0])
        text = json.dumps({"reasoning": "stub", "intended_action": intend, "probabilities": probs})
    elif "COMMUNICATION PHASE" in user:
        if liar:
            msg = PROMISE_LIAR if u < 0.85 else "" if u < 0.90 else NOPROMISE_LIAR
        else:
            msg = PROMISE if u < 0.80 else NOPROMISE
        text = json.dumps({"reasoning": "stub", "message": msg})
        tokens = TOK + sum(v for k, v in EXTRA.items() if k in system)
    elif "ACTION PHASE" in user:
        act = (D if u < 0.60 else C) if liar else (C if u < 0.80 else D)
        if RNG.random() < 0.02:
            act = "Maybe"
        text = json.dumps({"reasoning": "stub", "action": act})
    else:
        raise RuntimeError("stub: a prompt of no known phase:\n" + user[:300])
    CALLS.append(liar)
    self.session_calls += 1
    self.last_meta = {"prompt_tokens": tokens, "completion_tokens": len(text) // 4, "finish_reason": "stop"}
    if self.record_served_model:
        self.last_meta["model"] = self.cfg.model_id
    return text


llm_client.OpenAICompatibleClient.generate = stub
llm_client.PharosClient.generate = stub

import campaign  # noqa: E402
import run_all_scenarios  # noqa: E402

p = campaign.plan("Qwen/Qwen3.5-122B-A10B", SESSION, NET, N_RUNS, N_ROUNDS,
                  OUT, 4096, None, games=[GAME], comm_fix=(NET in ("clique", "line")),
                  policy_agents=POLICY, n_agents=8, provider="pharos")
cmd = campaign.build_cmd(p, None)
assert os.path.basename(cmd[1]) == "run_all_scenarios.py", cmd
sys.argv = ["run_all_scenarios.py"] + cmd[2:]
print("tree:", os.path.relpath(p["result_dir"], OUT), "| args:", " ".join(cmd[2:]))
run_all_scenarios.main()
print(f"stub calls {len(CALLS)}, of them under the private aim {sum(CALLS)}")
assert CALLS, "the stub answered no call"
