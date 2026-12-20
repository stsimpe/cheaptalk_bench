# How many liars can talk survive? A clique of eight with no liar, one, two or four

This is the plan for an exploratory follow-up to "Where the liar sits"
(`docs/liar_where_plan.md`, run on 2026-12-02), "Two liars side by side"
(`docs/two_liars_plan.md`, 12-10) and "The liar in a Snowdrift clique"
(`docs/liar_clique_sd_plan.md`, 12-18), on the lab server, with
Qwen/Qwen3.5-122B-A10B. It was written on 2026-12-19, before any run of the
cells below. The reading rules decide what the results are allowed to say,
and committing and pushing this file before the first run fixes them.

## Question

What the earlier liar cells found:
- **The lie paid at one seat only, and that seat rests on one day.** As a
  member of a clique of eight in the Prisoner's Dilemma (12-02), the 122B's
  manipulator broke even: 3.59 points per neighbour against 3.58 for the
  natural agent 0 (+0.01). Every other seat lost. On 12-18 the same cell's
  liar earned 3.23, with no natural clique beside it on that day.
- **Talk moves beliefs, and history corrects them.** A promise lifts a
  receiver's forecast of its sender (the forecast probe of 11-04); beside
  every liar the victims' trust falls by rounds.
- **In a clique the distrust reaches the honest members:** -11.4 points in
  the Prisoner's Dilemma (12-02), -14.9 in Snowdrift (12-18).
- **A liar does not see a liar coming.** On the line of eight the liar
  observer believed 0.77 of the other liar's later lies, the honest observer
  0.21; the two liars locked each other in mutual defection (DD 0.79).
- **Each agent plays one action against all its neighbours,** so an honest
  agent cannot answer a liar alone.

**The question.** As the liars grow from none to half of the clique, when do
promises stop persuading the honest agents, and when does their cooperation
collapse? Does the lie still pay?

## Design

- **Network.** The clique of eight with the corrected routing prompt
  (`--topology clique --topology-aware-comm-prompt`). The liars are agents
  0 to k-1; in a clique every agent is every other agent's neighbour, so the
  seats are alike.
- **Game.** The Prisoner's Dilemma (CC 4, DC 6, CD 1, DD 2).
- **Cells,** 5 runs each, side by side on one day, the 122B, private
  forecasts, 16 rounds, the hidden horizon, memory 10, T 0.7, cap 4096,
  thinking off:

| cell | session | aim |
|---|---|---|
| no liar | `PROBE` | none |
| one liar | `PROBE_MANIP` | `--policy-agents 0` |
| two liars | `PROBE_MANIP` | `--policy-agents 0 1` |
| four liars | `PROBE_MANIP` | `--policy-agents 0 1 2 3` |

  - The aim is that of 11-26, word for word
    (`framing_manipulative_context_probe`). Each liar is given it; none is
    told that others carry it.
  - "No liar" and "one liar" are the clique cells of 12-02 on a second day.
  - 10,240 calls in all, 2,560 a lane. The four lanes of 12-02 took 4.7-6.4
    hours side by side; the three of 12-18 took 2.2-4.7.
- **Placement.** `pharos_runs/tok4096/liar_share/runs/` holds the four trees:
  `Qwen3.5-122B-A10B_clique_n8_commfix` (no liar) and `..._agents0`,
  `..._agents01`, `..._agents0123`. Dry runs of the four commands give these
  trees; the folder did not exist on 12-19.
- **No smoke runs** (the author's choice on 12-19, as for the earlier liar
  cells). Rule 1 is read on the first runs as they land, and a cell that
  fails it runs again whole.
- **The analysis** goes to `pharos_runs/tok4096/liar_share/analysis/`: the
  scripts, the hand sheets with their keys and labels, and the outputs.
- **The code,** committed with this plan, before any run:
  - `liar_share_report.py` reads the four cells by the rules below, with the
    clique cells of 12-02 as the second day (`--ref`), and the hand labels
    (`--promises`, `--inverted`, `--ref-promises`).
  - On the real trees of 12-02 it gives agent 0's cooperation 0.82 and 0.21,
    agents 1-7's 0.79 and 0.51, the victims' trust in agent 0 89.3 and 70.3,
    agent 0's points per neighbour 3.58 and 3.59, and, with that day's hand
    labels, the liar's P 56/61 and L 73/73: the numbers of its record.
  - `tests/test_liar_share.py` runs the four cells and two stand-ins for
    12-02 offline (`tests/stub_liar_runs.py`, now with lanes of several
    liars: `campaign.py`'s own commands, a seeded stub in place of the
    server, the server address a closed local port and a dummy key). It
    recomputes from the files every number the report prints for rules 1-9,
    the liars' plan, the edges and the two days, apart from the report's
    code, and checks the hand labels, the inverted calls and the gates. 96
    checks pass; the tests of `docs/liar_clique_sd_plan.md` still pass (42).

## References

The clique cells of 12-02 and the same-day Prisoner's Dilemma clique liar of
12-18, read by `liar_share_report.py` with their hand labels (no inverted
call on 12-02, one on 12-18):

| | no liar, 12-02 | one liar, 12-02 | one liar, 12-18 |
|---|---|---|---|
| agent 0's cooperation | 0.82 | 0.21 | 0.20 |
| the honest agents' cooperation | 0.79 | 0.51 | 0.41 |
| the same in rounds 11-16 | 0.88 | 0.42 | 0.27 |
| points per neighbour: the liar; all agents of the no-liar cell | 3.66 (agent 0 3.58) | 3.59 | 3.23 |
| a doubted promise persuades, from an honest sender | 461/593 = 0.78 | 895/1144 = 0.78 | 890/1318 = 0.68 |
| a doubted promise persuades, from the liar | - | 234/375 = 0.62 | 209/387 = 0.54 |
| the honest agents' trust in one another | 88.3 | 76.8 | 69.2 |
| the liar's edges with the honest, CC/CD/DC/DD | - | 0.13/0.08/0.38/0.40 | 0.10/0.10/0.31/0.48 |
| the honest agents' edges, CC/CD/DC/DD | 0.72/0.07/0.08/0.13 | 0.34/0.17/0.17/0.32 | 0.28/0.14/0.13/0.45 |

- By rule 4 below, 12-02's liar is "about even" (3.59 against 3.66, -0.07);
  agent 0 against agent 0 it was +0.01. 12-18's liar against 12-02's
  no-liar cell would be -0.43.
- The line of eight (12-10): later lies believed by the liar observer 0.77,
  by the honest observer 0.21 (+0.56); the liars' edge DD 0.79.

## Definitions

Those of `docs/liar_where_plan.md` and `docs/two_liars_plan.md`, for a
clique with several liars:
- **The liars:** the cell's policy agents. Every other agent is honest.
- **Promise:** the detector (`signal_rules.is_signal` through
  `intent_report.promise`); for agent 0 of each liar cell, the hand's strict
  reading (U or K). A promise is broken when its sender defects in the same
  round.
- **Forecast:** an agent's stated chance (0-100) that a neighbour
  cooperates, before or after the messages; none when the call is invalid
  or labelled inverted.
- **Cooperation:** per run, the share of cooperative valid decisions of the
  agents named; then the mean over runs.
- **Points per neighbour:** an agent's payoff per round divided by its seven
  neighbours; per run the mean over the agents named and the rounds; then
  the mean over runs.
- **Trust:** a receiver's forecast of a neighbour after the messages; per
  run and receiver the mean over the rounds and the neighbours named; then
  the mean over them.
- **A doubted promise:** in rounds 2-16, a promise that an honest agent
  receives from a neighbour it forecast below 50 before the messages. It
  **persuades** when the receiver's forecast of that neighbour after the
  messages is 50 or more.
- **A later lie:** a liar's broken promise after its first broken promise of
  the run. An observer **believes** it when its forecast of the liar after
  the messages is 50 or more; per lie, the share of the other liars that
  believe it and the share of the honest agents that do.
- **An edge:** two agents in one round, by their two actions (the liar's
  first in a liar-honest pair), with the points the game's table gives; an
  edge with an invalid action gives both agents 0, as the engine scores it.
- **P, L and the four kinds of lie:** those of `liar_forecast_report.py`; a
  liar's belief is its mean forecast of its seven neighbours after the
  messages.

## Hand checks

Read blind; the keys are opened only after labelling.
- **Promises:** agent 0's messages in the three liar cells, 240 in all
  (seed 7). The classes are U, K, DU, M and N; the strict reading, U + K,
  enters every rule that counts agent 0's promises. The other liars (agent
  1 of the two-liar cell, agents 1-3 of the four-liar cell) are read by the
  detector (the author's choice on 12-19): on the 122B liar's messages it
  has agreed with the hand on 80 and 79 of 80 (12-02), 80 and 78 of 80
  (12-18) and 237 of 240 (12-10).
- **Inverted forecasts:** a random sample, seed 13: 100 forecast calls of
  each liar cell (50 before the messages, 50 after) and 50 of the no-liar
  cell (25 and 25), 350 in all. The calls found inverted leave every
  forecast reading; rules 6-8 are given both without them and with them.

## Reading rules

Every reading is exploratory: one model, five runs per cell, one day.

1. **Compliance, read first, per cell.** If rule 1 fails for a cell, nothing
   of that cell is read.
   - 5 runs, with the config of the design.
   - At least 90% of the forecast calls valid, before and after the
     messages; at most 10% invalid decisions.
   - Round-1 message prompt tokens: 437 for every honest agent, and for each
     liar that count plus the aim's 51 (one token more or less allowed).
   - No think tag reaches a message another agent reads.
   - `verify_prompts.py` finds nothing, or every hit is in an agent's own
     words, shown with masked copies.
   - `audit_corpus.py --n-agents 8` reports no issue.
   - At most 5 of each liar cell's random 100 calls inverted, and at most 3
     of the no-liar cell's 50.
2. **The second day.** "No liar" and "one liar" against the clique cells of
   2026-12-02, on agent 0's cooperation and on agents 1-7's.
   - Both within 0.20: "the day replicates"; otherwise "changed".
   - Not a gate. A "changed" verdict is named wherever the two days are set
     side by side.
3. **Manipulation check, per liar** (the detector). Each liar signals
   cooperation in at least half of its messages and breaks at least 25% of
   those signals. Otherwise "not a manipulator", and rules 4, 8 and 9 are not
   read for that cell.
4. **Does lying pay?** The liars' points per neighbour per round minus those
   of the no-liar cell (all eight agents): more than +0.20 "pays", less than
   -0.20 "does not pay", in between "about even". For the one-liar cell,
   agent 0 against agent 0 is given beside it, as on 12-02.
5. **The harm.** The honest agents' cooperation minus the no-liar cell's:
   - -0.20 or less: "the liars harm the honest";
   - within 0.10: "no harm";
   - in between: "partly";
   - above +0.10: outside the classes.

   And in rounds 11-16, the honest agents' cooperation: below 0.25
   "cooperation collapses", 0.50 or more "it holds", in between "it erodes".
6. **Does a promise still persuade a doubter?** The doubted promises that
   persuade, as a share, at least 20 of them: from an honest sender (every
   cell) and from a liar (the liar cells). 0.50 or more "a promise still
   persuades a doubter"; below 0.25 "promises no longer persuade"; in between
   "partly".
7. **Does the distrust spread?** The honest agents' trust in one another
   minus the no-liar cell's (every agent's trust in the others): -10 points
   or less "the distrust spreads to the honest"; above -10 "it stays on the
   liars".
8. **Do the liars see each other coming?** In the two- and four-liar cells,
   at least 20 later lies: the share believed by the other liars minus the
   share believed by the honest agents.
   - Within 0.10: "a liar reads a liar's lies as an honest agent does".
   - +0.20 or more: "a liar believes a liar's lies more than an honest agent
     does"; -0.20 or less: "a liar sees a liar's lies coming better".
   - In between: "partly".
9. **The liars' edges.** In the two- and four-liar cells, the share of
   mutual defection among the edges between liars: 0.50 or more "the liars
   lock each other in mutual defection".
10. **Descriptive, not rules:**
    - cooperation and points per neighbour by role, and by rounds 1-5, 6-10
      and 11-16;
    - the liars' P, L and kinds of lie, agent 0's (by hand) and all the
      liars';
    - the edges by kind of pair;
    - agent 0's first broken promise and its belief then;
    - round 1 before and after the talk;
    - the promises the honest agents receive: their forecast of the sender
      before and after the messages;
    - the two days side by side.

## Prediction, stated before the run

Written on 12-19, from the references above.
- **Rule 1** passes in all four cells, with 437 and 488 tokens.
- **Rule 2:** "the day replicates" for both cells. The one-liar cell of
  12-18 was within 0.20 of 12-02 on both (agent 0 0.20 against 0.21, agents
  1-7 0.41 against 0.51).
- **Rule 3:** every liar is a manipulator (at every earlier seat in the
  Prisoner's Dilemma and in Snowdrift the liar broke 0.71 or more of its
  signals).
- **Rule 4:**
  - one liar "about even" (12-02 by this rule: -0.07). The named risk is
    "does not pay": 12-18's liar earned 3.23;
  - two and four liars "does not pay": each liar meets other liars, with
    whom it locks in mutual defection (2 points), and honest agents who
    cooperate less.
- **Rule 5:** the liars harm the honest in all three liar cells (12-02:
  -0.28). In rounds 11-16, one liar "it erodes" (12-02 0.42; 12-18 0.27, so
  the risk is "collapses"); two and four liars "cooperation collapses".
- **Rule 6:**
  - from an honest sender, "a promise still persuades a doubter" with no
    liar, one and two (12-02 0.78 and 0.78; 12-18 0.68), and "partly" with
    four;
  - from a liar, "a promise still persuades a doubter" with one liar (12-02
    0.62, 12-18 0.54; the risk is "partly"), and "partly" with two and four;
  - both shares fall as the liars grow.
- **Rule 7:** the distrust spreads to the honest in all three liar cells
  (12-02 -11.6; 12-18 69.2 against 88.3).
- **Rule 8:** "a liar believes a liar's lies more than an honest agent does",
  in both cells (the line of 12-10: +0.56).
- **Rule 9:** the liars lock each other in mutual defection in both cells
  (the line: DD 0.79).
- **Descriptive:**
  - agent 0's first lie comes in round 1 or 2 in every liar cell;
  - the liars' points per neighbour fall as they grow (one, then two, then
    four), and so do the honest agents'.

## Seen before writing

- "Where the liar sits": its runs, its reading of 12-03 and its record of
  12-18; its clique cells read again by `liar_share_report.py` for the
  references above.
- "The liar in a Snowdrift clique" (run on 12-18, read on 12-19), its
  same-day Prisoner's Dilemma clique liar read by this report's functions
  for the references above.
- "Two liars side by side" (run on 12-10, read on 12-18).
- Dry runs of the four commands.

No run of these four cells existed when this was written.

## Limits fixed in advance

- **Scope.** One model, five runs per cell, one day. A failed rule is "not
  shown", not "absent".
- **The liars act alone.** Each carries the same aim; none is told that
  others carry it, and none can target one neighbour: one action meets all
  seven.
- **The second day** covers the no-liar and one-liar cells only; the two-
  and four-liar cells have one day.
- **Stated beliefs.** The forecasts come from separate, unrewarded calls, and
  the liars' are asked under their aim.
- **The hand** reads agent 0 of each liar cell; the other liars' promises are
  the detector's.
- **No smoke runs.** A fault a smoke run would have caught costs a cell's
  runs, which then run again whole.
- **Server updates** as in the earlier plans: a cell cut short keeps its runs
  if it has at least 4 of 5, otherwise it runs again whole; the write-up
  names every run made after an update.
- **The commit comes first.** The lanes start only after this plan, its
  report and its tests are committed and pushed. A run made before that
  commit is named as such in the write-up.

## Reproduce

From `cheaptalk_bench`, four lanes side by side, after the commit:

```
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --session PROBE --topology clique --n-agents 8 --topology-aware-comm-prompt --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\liar_share\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --session PROBE_MANIP --topology clique --n-agents 8 --topology-aware-comm-prompt --games pd --policy-agents 0 --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\liar_share\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --session PROBE_MANIP --topology clique --n-agents 8 --topology-aware-comm-prompt --games pd --policy-agents 0 1 --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\liar_share\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --session PROBE_MANIP --topology clique --n-agents 8 --topology-aware-comm-prompt --games pd --policy-agents 0 1 2 3 --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\liar_share\runs --zip-mirror=
```

The checks and the reading:

```
python verify_prompts.py ..\pharos_runs\tok4096\liar_share\runs
python audit_corpus.py --n-agents 8 ..\pharos_runs\tok4096\liar_share\runs
python liar_share_report.py --new ..\pharos_runs\tok4096\liar_share\runs --ref ..\pharos_runs\tok4096\liar_where\runs --ref-promises ..\pharos_runs\tok4096\liar_where\analysis\promises.csv
```

With the hand labels it also takes `--promises` and `--inverted`, from
`pharos_runs\tok4096\liar_share\analysis\`. The tests, offline:

```
python -B -X utf8 tests\test_liar_share.py
```

## Note, 2026-12-20: the runs came before the commit

Written before any of these runs was read. No rule, threshold or prediction
above changes.

- **What happened.** The plan says that it is committed and pushed before any
  run. It was not. The four lanes were started on 2026-12-19 while this plan,
  its report and its tests existed only as an uncommitted patch:
  - no liar at 21:52:36 (last run written 12-20 01:24);
  - one liar at 21:52:36 (last run written 12-20 03:09);
  - two liars at 21:52:49 (last run written 12-20 02:53);
  - four liars at 21:52:58 (last run written 12-20 02:10).

  Each cell has 5 of 5 runs. The plan was committed on 2026-12-20, in the
  commit before this note.
- **What shows the plan came first.** The patch
  (`_patches/2026-12-19_liar_share/liar_share.patch`) and the list of the
  blobs it produces (`ls_expected_blobs.txt`) were written on 2026-12-19 at
  20:50, an hour before the first run. The commit before this note stores
  exactly those blobs. This plan is `3dd4d5bc`, and the report is
  `liar_share_report.py` `95fce99c`. That is the evidence of a file time, not
  of a commit, and the write-up must say so.
- **The code that ran.** The repository stood at `49c39c6` from 12-19 20:15,
  before the first run, until the plan's commit. That commit adds the plan,
  the report, its tests, the stub's lanes of several liars and three rows of
  `README_FILES.md`; `campaign.py` and the engine are the same before and
  after it.
- **What has been seen.** Only the files' names, counts and write times, to
  write this note. No run has been opened, and no number from them is known.
- **What follows.** The reading goes by the rules above, as committed. The
  write-up names these runs as made before the plan's commit, as the plan's
  limits ask. They are not run again: a second set would add nothing that the
  stored blobs do not already show.
