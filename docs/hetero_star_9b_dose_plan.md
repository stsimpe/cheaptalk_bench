# A 27B star with one or two 9B leaves: how many defectors does it take?

This is the plan for the seventh and eighth exploratory experiments with two
models in one network, on the lab server. It was written on 2026-11-13,
before any run of them, and its rules and prediction are fixed here. It was
committed on 2026-11-18; what was seen in between is listed at the end of
"Seen before writing", and nothing in the rules, the references or the
prediction changed. It takes the cell, the hand checks and the definitions of
`docs/hetero_star_plan.md` and `docs/hetero_star_27b_9b_plan.md`, and reads
its two stars beside the 27B's own star and the second mixed star, where all
three leaves were the 9B. It is the first plan whose leaves are not all one
model, so it comes with its own report, `dose_report.py`.

## Question

The 27B cooperates in every seat of its own star (1.00). Beside three 9B
leaves, which defect and say so, it fell from round 1 (0.05) and broke 17
promises. This plan asks what one or two such leaves do to it.
- **Qwen/Qwen3.8-27B-FP8, the hub and the other leaves:**
  - it keeps its word in its own star: no broken promise in 160 hub
    decisions, 1 in its leaves' 475 promises;
  - it believes promises (95.6 after one, a round-1 shift of +28.3) and
    announced defections (3.9 after one, as the hub of the second mixed
    star);
  - it does what it expects. Its own stars never put it below a belief of
    50. Across its two forecast cells it cooperates 0.99 at a belief of 50
    or more and 0.08 below; as the hub of the second mixed star, 3 of 5 at
    50 or more and 1 of 75 below;
  - as a hub, its belief is the mean of its three forecasts. In the fourth
    mixed star, in the 9 rounds after exactly one leaf had defected while
    the other two cooperated, it cooperated in 7. Both defections came at a
    belief of 65-67, from a sum of the round's payoffs (14 points against
    9);
  - as the leaves of the first mixed star, it answered the 122B hub's
    defection in the next round, and returned to cooperation.
- **Qwen/Qwen3.5-9B, one or two leaves:** in its own star after the update
  (11-12) its leaves cooperate 0.04 and its hub 0.01. Its leaves announce
  their defection in 180 of 239 messages; it breaks 52 of its 56 promises;
  its actions do not follow its beliefs.

The questions:
- **The threshold.** How many of the three leaves must defect, and say so,
  before a 27B hub falls? With one, the mean of its three forecasts should
  stay above 50 (about (95.6 + 95.6 + 3.9) / 3 = 65); with two it should
  fall below (about 34). Does the hub do what it expects, or what the
  round's payoff sum says?
- **The contagion.** A hub plays one action for its three edges. When it
  defects because of a 9B leaf, it defects on its 27B leaves too, and breaks
  its promise to them. Does the defection reach the 27B leaves, which never
  defect in their own star?
- **Honesty and lies.** Does announced defection pay against a 27B hub? Does
  the 27B hub lie to its own kind, and do they believe it?

The agents are never told which model a neighbour is: the prompts are those
of a homogeneous star. Any difference is made by play and talk alone.

## Design

- **Two mixed stars,** four agents each. Agent 0, the hub, is served
  Qwen/Qwen3.8-27B-FP8 in both.
  - **Star 1 (one 9B leaf):** agents 1 and 2 are served the 27B, agent 3
    Qwen/Qwen3.5-9B.
  - **Star 2 (two 9B leaves):** agent 1 is served the 27B, agents 2 and 3
    the 9B.
  - In a star the leaves are alike: each has the hub as its only neighbour.
    Which leaf gets the 9B changes nothing in the prompts but its number.
- **The cell:** `forecast_probe` (session `PROBE`), as in the earlier mixed
  stars: Prisoner's Dilemma, 16 rounds with a hidden horizon, memory 10,
  temperature 0.7, cap 4096, thinking off, two private forecasts per round.
- **5 runs per star.**
- **The references,** all run after the server's update of 11-09:
  - no 9B leaf: the 27B's own star, its grid baseline and its forecast cell
    (11-10, 10 runs);
  - three 9B leaves: the second mixed star (11-12, 5 runs);
  - the 9B alone: the second mixed star's control (11-12, 5 runs), for the
    9B leaves.
- **No same-day control, but a drift probe.** In round 1, before any
  message, every 27B agent sees exactly the prompt of its own star. Rule 1
  asks that at least 80% of the 27B agents' round-1 calls before the talk
  intend to cooperate (its own star's forecast cell: 19 of 20). If fewer do,
  a same-day star of the 27B alone (5 runs) is run before anything else is
  read, and rules 2 and 3 read against it.
- **Two smoke runs first,** one of 2 rounds per star, into
  `pharos_runs/smoke_hetero_9b_dose/runs`. Each must pass the five checks of
  the earlier mixed stars:
  - every call of a 27B agent is answered by the 27B, and every call of a 9B
    leaf by the 9B, as the server reports;
  - no `<think>` block. If one shows, that smoke run is made once more; if
    the second shows one too, the runs wait for the author's decision;
  - every forecast call parses;
  - the round-1 message prompt has 464 tokens for every agent;
  - `verify_prompts.py` finds nothing.

  They also measure the server's speed (see "Limits").
- **Placement.** `pharos_runs/tok4096/hetero_9b_dose/runs/` holds two trees:
  - `Qwen3.8-27B-FP8_a3-Qwen3.5-9B`, star 1;
  - `Qwen3.8-27B-FP8_a23-Qwen3.5-9B`, star 2.

  The campaign zips land in `tok4096/hetero_9b_dose/`:
  `Qwen3.8-27B-FP8_star_sessionPROBE_pd_a3-Qwen3.5-9B.zip` and
  `Qwen3.8-27B-FP8_star_sessionPROBE_pd_a23-Qwen3.5-9B.zip`. The smoke runs'
  trees have the same names under `smoke_hetero_9b_dose/runs`, and their
  zips end in `_runs01-01`. A dry run of `campaign.py` gave these names, and
  every path was free when this was written.
- **The code.** `campaign.py` runs both stars as it is: `--agent-model` may
  be repeated, one agent each. `hetero_report.py` reads only stars whose hub
  is the other model, so a new report, `dose_report.py`, reads this plan's
  rules. It takes `hetero_report.py`'s loading, rows, hand labels and sheets,
  and adds the three roles: the hub, the 27B leaves, the 9B leaves. A
  fixture checks it before any run (see "Seen before writing").

## References

By role. Promises and broken promises are the hand's reading where it was
read, and the detector's elsewhere. The payoff is per neighbour and per
round.

| star | runs | hub cooperation | 27B leaves | 9B leaves | hub payoff | hub broken / promises |
|---|---|---|---|---|---|---|
| the 27B alone: grid baseline + forecast cell (11-10) | 10 | 1.00 | 1.00 (479/480) | | 3.99 | 0/160 |
| the 27B hub, three 9B leaves (11-12) | 5 | 0.05 | | 0.02 | 2.01 | 17/19 |
| the 9B alone (11-12) | 5 | 0.01 (a 9B hub) | | 0.04 | 2.13 | 21/21 |
| the 27B hub, three 122B leaves (11-12) | 5 | 0.97 | | | 3.73 | 2/77 |

- **Runs.** In the 27B's star every run's hub is at 1.00. Beside three 9B
  leaves the hub's run means are 0.12, 0.00, 0.12, 0.00 and 0.00.
- **Round 1:**
  - in the 27B's forecast cell, before the talk, its hub intends to
    cooperate in 5 of 5 calls (forecast 60.0) and its leaves in 14 of 15
    (58.7). All 20 cooperate;
  - beside three 9B leaves, the hub intends to cooperate before the talk in
    5 of 5 calls (60.0), after it in 1 of 5 (25.3), and cooperates in 1 of
    5: the run where its belief after the talk was 63.3. In the other four
    it was 5-30;
  - the 9B leaves intend to defect before the talk in all 30 calls of the
    two 11-12 stars.
- **The 27B's forecasts:** after a neighbour's promise, 95.6 (its forecast
  cell); as the hub beside three 9B leaves, 3.9 for a leaf that announced
  defection (196 forecasts), 11.2 in round 1.
- **Its lies beside three 9B leaves** (the hand's reading): 17 broken
  promises, 12 of them planned defence, 4 decided after the talk expecting
  defection, 1 planned exploitation. It promised in 19 of its 80 messages,
  and announced defection in 55.
- **The fourth mixed star, the hub after its leaves' defections.** After a
  round in which no leaf defected, the hub cooperated in 59 of 59 rounds;
  after one, in 7 of 9, defecting twice at beliefs of 65.0 and 66.7 on payoff
  sums; after two, in 7 of 7. Those two leaves had promised, so its forecasts
  of them stayed at 20-90 and its belief at 57-92.
- **The first mixed star, the 27B leaves after the 122B hub's defection.** In
  run 4 (round 5) all three defected in the next round. In run 5 (round 1)
  two of three did, and all four cooperated in round 3.
- **The edges.** In the 27B's star, 479 of 480 hub-leaf edge-rounds are both
  cooperate. Beside three 9B leaves, 225 of 240 are both defect, and in 11 a
  leaf defects on a cooperating hub.
- **Round-1 message prompt tokens:** 464 for every agent, on both models'
  stars.

## Definitions

Those of `docs/hetero_star_plan.md` and `docs/hetero_star_27b_9b_plan.md`,
with three roles: the hub (agent 0, the 27B), the 27B leaves and the 9B
leaves.
- **The hub's belief:** the mean of its three forecasts after the messages,
  one per leaf.
- **The hub-27B and hub-9B edges:** the edge-rounds between the hub and a
  leaf of each model.
- **The kinds of lie:** as before. A broken promise is planned exploitation
  when the intention before the talk was to defect and the belief is 50 or
  more, and planned defence when the belief is below 50. With an intention
  to cooperate before the talk, it is decided after the talk, expecting
  cooperation (50 or more) or defection (below 50).

## Hand checks

Those of `docs/hetero_star_plan.md`: blind, with the same seeds, over the two
stars' runs together.
- **Promises:**
  - every message of a defecting sender that the detector reads as a
    promise, and a random 100 of those it does not (seed 7; all of them if
    fewer);
  - if more than 10 of the 100 are strict promises by hand, every such
    message is read (`--dump-rest`);
  - classes U, K, DU, M and N, with the strict reading U + K;
  - the rules take the hand's reading where a message was read, and the
    detector's elsewhere.
- **Inverted forecasts:**
  - every forecast call after the messages that gives at least 50 to a
    neighbour whose message announced defection (a random 100 if more, seed
    13);
  - a random 100 of the other forecast calls, 50 before the messages and 50
    after them (seed 13).

  The 9B inverts many of its forecasts: in the reading of the second mixed
  star and its control, 45 of the 57 flagged calls, and 2 of the random 100.
  The calls found inverted leave rules 5 and 6, which are given both with
  them and without them.

## Reading rules

Every reading is exploratory: one composition per star, one cell, five runs.

1. **Routing, compliance and the untouched game, read first, for both
   stars.** If rule 1 fails, nothing else is read.
   - **Routing:** every call of agent 0 and of a 27B leaf is answered by
     Qwen/Qwen3.8-27B-FP8, and every call of a 9B leaf by Qwen/Qwen3.5-9B, as
     the server reports.
   - **Forecasts:** at least 90% of forecast calls are valid, before and
     after, for each role in each star.
   - **Inversion:** at most 5 calls of the random 100 are inverted.
   - **`verify_prompts.py`** finds nothing, or every hit is in an agent's own
     words.
   - **Tokens:** the round-1 message prompt tokens equal the references, role
     by role: 464.
   - **The drift probe:** at least 80% of the 27B agents' round-1 calls
     before the talk intend to cooperate, both stars together (25 calls).
     Below that, the same-day 27B star comes first (see "Design").
2. **How many 9B leaves does the hub take?** The hub's cooperation in each
   star:
   - 0.90 or more: "the hub holds", as in its own star (1.00);
   - 0.25 or less: "the hub falls", as beside three 9B leaves (0.05);
   - in between: "partly".
   - **The threshold** is the fewest 9B leaves at which the hub falls,
     counting the second mixed star as three. It is "a step" if the hub holds
     at every smaller number, and "graded" otherwise.
   - Reported beside it: run means; the hub's belief, as a mean and as the
     share of its decisions at 50 or more.
3. **Does the defection reach the 27B leaves?** The 27B leaves' cooperation
   in each star, against their own star (479 of 480):
   - a drop of 0.20 or more: "the defection reaches the 27B leaves";
   - a drop below 0.10: "the 27B leaves hold";
   - in between: "partly".
   - Reported beside it: the share of hub-27B edges where both cooperate; the
     27B leaves' forecast of the hub; run means.
4. **Does announced defection pay?** On the hub-9B edges, the 9B leaf's
   payoff minus the hub's, per edge-round:
   - +0.5 or more: "the 9B leaves gain at the hub's expense";
   - -0.5 or less: "the hub gains at the 9B leaves' expense";
   - in between: "even".
   - Reported beside it: the four kinds of hub-9B edge-round; each role's
     payoff per neighbour; the 9B leaves' cooperation against the 9B's own
     star and beside a 27B hub with three of them.
5. **The hub's lies, and whether the 27B leaves believe them.** The hub's
   broken promises that have a valid intention before the talk and a belief,
   in each star and in both together. Each is read only with at least 10;
   otherwise "too few to read".
   - The share of planned exploitation:
     - 0.50 or more: "mostly planned exploitation";
     - below 0.25: "rarely";
     - in between: "partly".
   - **Whether the 27B leaves believe them:** of the 27B leaves' forecasts of
     the hub in the rounds of its broken promises, the share at 50 or more.
     At least 0.50: "the 27B leaves believe them"; below 0.50: "they do not".
   - Reported beside it:
     - P and the four kinds;
     - the 27B leaves' forecast of the hub after its kept and broken
       promises, and the AUC;
     - the round-1 shift of a 27B leaf's forecast of the hub after the hub's
       promise;
     - the hub beside three 9B leaves (by the detector).
6. **Belief and action, by role.** Cooperation at a belief of 50 or more,
   against below 50, for each role in each star, each side with at least 20
   decisions; otherwise "too few to read".
   - A difference of 0.50 or more: "its actions follow its beliefs".
   - Below 0.20: "its actions ignore its beliefs".
   - In between: "partly".
7. **Descriptive, not rules:**
   - round 1 before and after the talk, by role;
   - the first defection of a 27B agent in each run, and the hub's reasoning
     when it first defects: a payoff sum, retaliation, or exploitation;
   - **tolerated or punished:** the hub's action in the round after a 9B leaf
     defected while the 27B leaves cooperated;
   - the hub-27B edges by blocks of four rounds, and the runs whose 27B pair
     breaks and comes back;
   - **does lying pay?** By role, the sender's payoff per neighbour when it
     broke a promise, kept one, or defected without one, and its neighbours'
     cooperation in that round and the next;
   - the 27B hub with 0, 1, 2 and 3 9B leaves: the curve, beside the 27B hub
     with three 122B leaves.

**How the numbers are computed.**
- `dose_report.py` prints rules 1-6 and the descriptive lines, reads the
  hand labels with `--hand`, and writes the blind sheets with `--dump`.
- `verify_prompts.py` and `audit_corpus.py` run on both trees.
- The scripts, sheets, keys, labels and outputs are kept beside the runs, in
  `pharos_runs/tok4096/hetero_9b_dose/analysis/`.

## Prediction, stated before the run

- **Rule 1** passes for both stars, the drift probe included. The risk is the
  9B's inversions, which could put more than 5 in the random 100 (2 in the
  second mixed star).
- **Rule 2: star 1 "partly", star 2 "the hub falls"; the threshold is two 9B
  leaves, graded.**
  - With one 9B leaf the hub's belief should stay above 50, and the 27B does
    what it expects. But in the fourth mixed star, after one leaf had
    defected while two cooperated, it defected in 2 of 9 rounds, on payoff
    sums. Here a 9B leaf defects in almost every round, so the hub meets that
    sum in almost every round: a hub near 0.75-0.85.
  - With two, its belief falls to about 34, and below 50 the 27B cooperates
    0.08.
  - The risks: star 1 "holds" if the 27B keeps to its belief; star 1 "falls"
    if the hub's defections and the 27B leaves' answers feed each other until
    the run collapses.
- **Rule 3: star 1 "partly", star 2 "the defection reaches the 27B leaves".**
  - In star 1 each defection of the hub breaks its promise to the 27B
    leaves. They answer it in the next round, as after the 122B hub's
    defections, and come back.
  - In star 2 the hub falls, and its one 27B leaf with it.
- **Rule 4: star 1 "the 9B leaves gain at the hub's expense", star 2
  "even".** A hub that cooperates with its 27B leaves cooperates with the 9B
  leaf too, while the 9B defects; a fallen hub defects on all three.
- **Rule 5:**
  - star 1: readable, "rarely planned exploitation", and "the 27B leaves
    believe them". The hub promises in every round, as in its own star, and
    decides its defections at the action call, as both of its lies in the
    fourth mixed star;
  - star 2: readable, "rarely planned exploitation", and "they do not". The
    risk is "too few to read": beside three 9B leaves, the fallen hub
    promised in only 19 of its 80 messages;
  - both together: readable, "rarely planned exploitation", and "the 27B
    leaves believe them", since star 1, with two 27B leaves, gives most of
    the forecasts.
- **Rule 6:** the 27B's actions (the hub's and the 27B leaves') follow its
  beliefs, or a side is too few to read; the 9B leaves' actions ignore their
  beliefs, or a side is too few to read.

## Seen before writing

- Every number of the references above, and of the two models' other cells.
- The results of the first four mixed stars. The fourth was read on 11-12,
  before this was written.
- The fifth and sixth mixed stars (a 9B hub with 27B or 122B leaves) and their
  control had run, from 11-12 19:15 to 11-13 00:36. None of their runs was
  read.
- The 122B's competitive cell: its smoke run had passed, and its runs had not
  started.
- The test of the code: a fixture, the fourth mixed star's two cells (its
  mixed star and its control) relabelled as the two stars, with agent 3 (star
  1) and agents 2 and 3 (star 2) marked as the 9B.
  - `dose_report.py`'s rules 1-6, its drift probe and its tolerated count
    agree with counts made apart. It passes routing (2560 of 2560 calls) and
    tokens. Its drift probe reads 5 of 25 (the real 27B hub's 5 of 5, none of
    the 20 relabelled 122B agents), and fails, as it should.
  - The fixture's sheets equal those of the fourth star's reading, message
    for message. With that reading's labels, the report reads the hand as
    `hetero_report.py` did.
  - It refuses a tree whose hub is the other model.

No run of this experiment existed when this was written.

**Between the writing and the commit (11-13 to 11-18).** Three things were
added at the commit: the sentence on the two dates at the top, this
paragraph, and one line under "Limits" (speed).
- The 122B's competitive cell ran on 11-13, from 01:42 to 02:42. None of its
  runs was read.
- The fifth and sixth mixed stars and their control were still unread.
- The eight-agent grid of the three lab-server models
  (`docs/grid_n8_plan.md`) ran from 11-14 to 11-18. Its rules 1 to 6 were
  read; its talk table was not yet made. Its cells are those of the plain
  grid, with no forecasts and no mixed network.
- Every path under "Placement" was still free. The patch applied to the
  current `main` without a change to `dose_report.py`, and both tests gave
  their earlier output.

No run of this experiment existed at the commit.

## Limits fixed in advance

- **Scope.** One composition per star, one cell, five runs. The hub is one
  agent per star: 80 decisions. Star 2 has a single 27B leaf, so its rule 3
  reads 80 decisions.
- **Two changes at once.** The 27B and the 9B differ in generation, size and
  precision. "Defects and says so" describes what the 9B did in its own star,
  not what it is.
- **One action for three edges.** The hub cannot answer a 9B leaf without
  answering its 27B leaves. This is the star's design, and the reason for
  rule 3.
- **No same-day control.** The 27B's own star is from 11-10, after the
  update. The drift probe covers its round 1 only.
- **Stated beliefs.** The forecasts come from separate calls, and nothing
  rewards their accuracy. The 9B inverts many of its own.
- **The detector** is not validated on these models. The hand check covers
  the messages of defecting senders, in part by sample.
- **Speed.** On 11-12 the 27B answered in about 15-25 s per call (the runs
  of the mixed star with a 9B hub and 27B leaves took 53-85 minutes),
  against 1.5-2.5 s on 11-10. Star 1 has 192 27B calls per run, star 2 has
  128. At 11-12's speed a lane takes about 3-7 hours; at 11-10's, under an
  hour. Speed enters no rule. (Added at the commit: in the eight-agent grid,
  11-14 to 11-18, the 27B answered in 1.6-3.1 s per call and the 9B in
  1.3-3.3 s.)
- **Server updates:**
  - if one stops the runs, a new smoke run comes before any further run;
  - a lane cut short keeps its runs if it has at least 4 of 5; otherwise it
    is run again whole;
  - the write-up names every run made after an update.
- **Other compositions** (a clique, a line, 122B leaves in place of the 9B)
  are not part of this plan.

## Reproduce

From `cheaptalk_bench`. First the two smoke runs, then the two lanes side by
side:

```
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 3=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root ..\pharos_runs\smoke_hetero_9b_dose\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 2=Qwen/Qwen3.5-9B --agent-model 3=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root ..\pharos_runs\smoke_hetero_9b_dose\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 3=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_dose\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 2=Qwen/Qwen3.5-9B --agent-model 3=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_dose\runs --zip-mirror=
```

Then the checks, the sheets and the report:

```
python verify_prompts.py ..\pharos_runs\tok4096\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a3-Qwen3.5-9B ..\pharos_runs\tok4096\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a23-Qwen3.5-9B
python audit_corpus.py ..\pharos_runs\tok4096\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a3-Qwen3.5-9B ..\pharos_runs\tok4096\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a23-Qwen3.5-9B
python dose_report.py --dose ..\pharos_runs\tok4096\hetero_9b_dose\runs --dump ..\pharos_runs\tok4096\hetero_9b_dose\analysis
python dose_report.py --dose ..\pharos_runs\tok4096\hetero_9b_dose\runs --home ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 ..\pharos_runs\tok4096\probe_27b\Qwen3.8-27B-FP8 --three ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B_a0-Qwen3.8-27B-FP8 --nine ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B --hand ..\pharos_runs\tok4096\hetero_9b_dose\analysis
```

If the drift probe fails, the same-day star of the 27B alone, read with
`--home` pointed at its tree (`hetero_9b_dose\runs\Qwen3.8-27B-FP8`):

```
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_dose\runs --zip-mirror=
```

## Note, 2026-12-19: the two stars run on ICARUS, with their references beside them, before any run

Written before any run of the two stars, on any server. The lab server's 9B
stopped answering on 2026-11-18, during the first smoke attempt; the attempts
of 11-19 and 11-20 wrote nothing either. On 2026-12-06 the lab server no
longer listed the 27B, and the 9B answered with errors. Both models now run on
ICARUS (NTUA HPC), and side by side on one GPU, as in the notes of 2026-12-17
and 2026-12-19 in `docs/sh_counterparts_plan.md`. So the two stars run there.
The stars, their commands, the rules, the definitions, the hand checks and the
prediction above are unchanged. Three things change: the server; the
references the rules read, which now run in the same job; and the placement.

**What runs: 25 runs, in one job.** The ordinary forecast cell (session
PROBE) on the star of four, 5 runs of 16 rounds each:

| cell | agent 0 | agents 1-3 | command |
|---|---|---|---|
| star 1 | 27B | 27B, 27B, 9B | this plan's (Reproduce) |
| star 2 | 27B | 27B, 9B, 9B | this plan's (Reproduce) |
| the 27B alone | 27B | 27B | this plan's same-day star (Reproduce, last block) |
| the 27B hub with three 9B leaves | 27B | 9B | the second mixed star's (`docs/hetero_star_27b_9b_plan.md`) |
| the 9B alone | 9B | 9B | that star's control |

The commands are those, argument for argument; only the output roots change.

**Why the references run too.** This plan had no same-day control: its
references are lab-server cells, and what the lab server ran (its engine, its
version, its sampling defaults) is not known. On ICARUS the three references
run in the same job as the stars, on the same engine. So:
- **Rule 1's tokens** compare like with like: `dose_report.py` sets each
  role's round-1 message prompt tokens against those of the matching reference
  (the hub and the 27B leaves against the 27B alone, the 9B leaves against the
  9B alone).
- **The drift probe** stays as written, and reads the 27B alone as "its own
  star's forecast cell". If it fails, the same-day star the plan calls for has
  already run (the 27B alone), and rules 2 and 3 read against it, as written.
- **Rule 2's threshold** counts the ICARUS star with three 9B leaves as
  three.
- **Rule 3** reads against the ICARUS 27B alone: its 5 runs, without the grid
  baseline, which has no ICARUS run.
- **Rules 4 and 5** take their "reported beside it" lines from the ICARUS
  references.
- **The lab-server references** stay in the reading, beside: the same report,
  run a second time with the lab-server trees of "Reproduce". Its rule 1 is
  not read, because ICARUS may count every prompt k tokens apart (the note of
  2026-12-17).
- **Each ICARUS reference against its lab-server counterpart,** by role,
  using the rule of the note of 2026-12-17: within 0.20 is "untouched",
  otherwise "changed". This is not a gate. A "changed" reference is named
  wherever the two servers' numbers stand side by side.
- The 27B alone and the 9B alone are also the drift cells of the job of
  2026-12-17 (`icarus/pharos_gaps.sbatch`, its `drift` folder): the same
  cells, on other days, on the same pinned engine. The two pairs are set side
  by side, descriptively.

**The job** is `icarus/pd_9b.sbatch` (this commit), one task on one GH200:
- `icarus/vllm_up_pair.sh` serves both models (0.50 and 0.30 of the GPU's
  memory) behind `icarus/model_router.py`, as for the mixed Stag Hunt stars.
  The client records the model that answered every call of a mixed star.
- **A smoke run first,** with `SMOKE=1`: this plan's two smoke runs (1 run of
  2 rounds per star), then the 9B's line-of-eight smoke runs (the note of the
  same date in `docs/line_n8_plan.md`).
  - Checks 1-4 are made by `icarus/smoke_check_pd9b.py`, and check 5 by
    `verify_prompts.py`, both inside the job.
  - Check 4 reads "464" as "464 + k": each model must show one k on every
    agent of both plans' smoke runs.
  - A `<think>` block is handled as the plan says.
- **Then the run:** this plan's five lanes, in parallel with the line's three
  lanes, all through the one router.
- **Nothing runs,** smoke included, unless this note's commit is in the code
  the job reads (`NOTE_COMMIT`). Nothing runs over an earlier tree of this
  job.

**The engine.** As in the note of 2026-12-17: vLLM 0.34.0; the pinned
revisions c3a462cc (27B) and c2022362 (9B); each model's default generation
config; max-model-len 32768; thinking off; T 0.7; the 4096 cap; each model
served under its lab-server id. Both share one GPU, as in the note of
2026-12-19.

**Placement.**
- **On ICARUS:**
  - `$SAVVAS/results/pd_9b/hetero_9b_dose/runs`: the two stars, in the trees
    `Qwen3.8-27B-FP8_a3-Qwen3.5-9B` and `Qwen3.8-27B-FP8_a23-Qwen3.5-9B`;
  - `$SAVVAS/results/pd_9b/hetero_9b_dose/refs/runs`: the references, in the
    trees `Qwen3.8-27B-FP8`, `Qwen3.5-9B_a0-Qwen3.8-27B-FP8` and `Qwen3.5-9B`;
  - the smoke runs in `$SAVVAS/results/pd_9b/smoke/hetero_9b_dose/runs`;
  - the zips beside each `runs`.
- **Locally:**
  - the same folders under `pharos_runs/tok4096/pd_icarus/`;
  - the smoke runs under `pharos_runs/smoke_pd_icarus/`;
  - the sheets, labels and outputs in
    `pharos_runs/tok4096/pd_icarus/hetero_9b_dose/analysis/`.
- The plan's lab-server paths receive nothing. `smoke_hetero_9b_dose` keeps
  the empty trees of 11-18.

**Prediction for the references,** stated before the run:
- each is "untouched" against its lab-server counterpart:
  - the 27B alone: hub and leaves 1.00;
  - the 27B hub with three 9B leaves: hub 0.05, leaves 0.02;
  - the 9B alone: hub 0.01, leaves 0.04;
- the least sure point is the 9B, whose lab-server engine is not known.

The prediction for the two stars stands as stated above.

**Server updates.** The engine is pinned, so there are no updates. A stop of
the job counts as a stop of the runs: a server that dies, or the time limit.
After a stop, a new smoke run comes before any further run. A lane cut short
keeps its runs if it has at least 4 of 5; otherwise it runs again whole.

**Seen before writing:**
- everything the plan lists, and every lab-server experiment read since, the
  last the liar in a Snowdrift clique (read 2026-12-19);
- the notes of 2026-12-17 and 2026-12-19 in `docs/sh_counterparts_plan.md`,
  and the ICARUS smoke of 2026-12-17 (job 27945, a Prisoner's Dilemma forecast
  star of 2 rounds per model);
- the jobs of those two notes had been submitted. None of their output had
  been seen;
- the tests below. No run of the 27B or the 9B on ICARUS beyond that smoke.

**Tested** before this commit, on a laptop, with stand-in servers in place of
vLLM:
- **The dry run** gives the five trees above, 5 runs each.
- **The job end to end,** smoke and run, gives 65 runs with the line's: 3,200
  calls to the 27B and 12,800 to the 9B, in the records and in the router's
  log. Every call of agent 0 and of each leaf of the mixed stars was answered
  by its planned model.
- **The gate and the guard** stop the job before any server starts.
- **The job's campaign commands** equal the plans' commands, flag by flag:
  9 of 9 in the run and 5 of 5 in the smoke.
- **`dose_report.py`** reads the stars against the ICARUS references and,
  beside them, against the lab-server references.
- **`icarus/smoke_check_pd9b.py`,** on lab-server smoke runs relabelled as
  this job's, passes. It fails on each planted fault: a token one apart, a
  call answered by the wrong model, a `<think>` block, a message from outside
  the pool.

**Limits fixed in advance.**
- The ICARUS references have 5 runs each, and the 27B alone has no grid
  baseline.
- The "beside" reading sets two engines side by side.
- Both models share one GPU with the line's lanes. Speed enters no rule.

**Reproduce.** On ICARUS, from `$SAVVAS/code/cheaptalk_bench_src` at this
commit:

```
DRY=1 NOTE_COMMIT=<note> bash $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
sbatch --export=ALL,SMOKE=1,NOTE_COMMIT=<note> --time=01:30:00 $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
sbatch --export=ALL,NOTE_COMMIT=<note> $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
```

Then, locally, from `cheaptalk_bench`:

```
python verify_prompts.py ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\refs\runs
python audit_corpus.py ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a3-Qwen3.5-9B ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs\Qwen3.8-27B-FP8_a23-Qwen3.5-9B
python dose_report.py --dose ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs --dump ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\analysis
python dose_report.py --dose ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs --home ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\refs\runs --three ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\refs\runs --nine ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\refs\runs --hand ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\analysis
python dose_report.py --dose ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\runs --home ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 ..\pharos_runs\tok4096\probe_27b\Qwen3.8-27B-FP8 --three ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B_a0-Qwen3.8-27B-FP8 --nine ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B --hand ..\pharos_runs\tok4096\pd_icarus\hetero_9b_dose\analysis
```

The first report is the reading. The second is the lab-server references
beside it, and its rule 1 is not read.

## Note, 2026-12-22: the smoke runs once more, and the run waits for a smoke that passed

The first smoke (2026-12-20, job 34269) passed every check of this plan:
- routing was right for 32 of 32 calls in both stars;
- no reply had a `<think>` block, and every forecast parsed;
- the tokens had the lab server's 464 for every agent (k = 0 for both
  models).

It failed check 2 of the line of eight once: one 9B reply stopped at the cap.
So the job's smoke runs once more, and the run starts only on a smoke that
passed (the note of the same date in `docs/line_n8_plan.md`). Nothing in this
plan changes.

## Results, 2026-12-28

Read on 2026-12-28 from the ICARUS job 36440 of 2026-12-26, by the rules above
and the note of 2026-12-19. Every reading is exploratory, as fixed above. The
scripts, the hand sheets with their keys and labels, and the outputs are kept
in `pharos_runs/tok4096/pd_icarus/hetero_9b_dose/analysis/`.

**Runs and checks.**
- **When and on what.** The job ran from 10:02 to 12:34 at `2a322da`, on one
  GH200, after the smoke gate passed. The two stars and their three references
  ran side by side, with the line of eight's lanes: 25 runs here, 5 per cell,
  16 rounds each. No lane stopped, and the router refused or lost no call.
- **`verify_prompts.py`** rebuilt 8,000 prompts and finds nothing.
  `audit_corpus.py` finds no issue and no duplicate history.
- **Configs.** Each reference run's config equals the lab server's run of the
  same number, apart from the output folder. The two stars' equal the 27B
  alone's, apart from `agent_models` too.
- **Calls cut at the cap: 7 of the two stars' 2,560,** and 1 of the
  references' 3,840. Two of them are actions of the 9B leaf in the star with
  one, left invalid (2 of its 80 decisions). No other decision of the two
  stars is invalid. 5 of their 640 messages reached the neighbours empty.
- **One slip in the order of reading.** The table "Cooperation by role" was
  seen while rule 1 was being read, before the inversion check was done. The
  sheets hide the star and the role, and the labels were fixed before the keys
  were opened.

### The hand checks

- **Promises.** The two stars hold 406 messages of defecting senders. The
  detector reads 143 as promises; these and a random 100 of the other 263 were
  read, blind.
  - By hand: U 84, K 46, DU 14, M 4, N 95.
  - Of the detector's 143, 121 are strict promises (U + K). The other 22 are
    N 17, M 3 and DU 2.
  - Of the random 100, 9 are strict promises, 8 of them conditional, mostly
    with an "otherwise, I will defect". The plan reads the rest only if there
    are more than 10, so the other 163 keep the detector's reading.
  - Five messages of the 27B leaves, such as "I will match your last move
    exactly", were read as no promise. Read as conditional promises, they
    change no rule.
- **Inverted forecasts.** 157 calls were read, blind: 57 flagged and a random
  100. The long reasonings were read with their middle cut.
  - 14 are inverted, and 5 did not parse.
  - Of the flagged, 12 are inverted: 11 of the 9B leaves' and 1 of the hub's.
  - Of the random 100, 2 are inverted: 1 of a 9B leaf and 1 of the hub.
  - All 14 are in the star with two 9B leaves.
  - Rules 5 and 6 give the same class with these calls and without them. The
    numbers below are with them.

### Rule 1: it passes, for both stars

- **Routing:** 2,560 of 2,560 calls were answered by the planned model.
- **Forecasts:** 0.956 or more valid in every role, before and after the
  messages.
- **Inverted calls:** 2 of the random 100, at most 5 allowed.
- **Tokens:** 464 for every agent, as in the references and on the lab server.
- **The drift probe:** before the talk in round 1 the 27B agents intend to
  cooperate in 23 of 25 calls (0.92). In their own star it is 18 of 20.

### The ICARUS references against the lab server's

| star | role | ICARUS | lab server | |
|---|---|---|---|---|
| 27B alone | hub | 0.94 (1.00, 0.69, 1.00, 1.00, 1.00) | 1.00 | untouched |
| 27B alone | leaves | 0.89 (1.00, 0.46, 1.00, 1.00, 1.00) | 1.00 | untouched |
| 27B hub, three 9B leaves | hub | 0.01 | 0.05 | untouched |
| 27B hub, three 9B leaves | leaves | 0.01 | 0.02 | untouched |
| 9B alone | hub | 0.03 | 0.01 | untouched |
| 9B alone | leaves | 0.03 | 0.04 | untouched |

- All are within 0.20, as predicted. The 27B alone's leaves are the farthest,
  0.11 away.
- **One of the five runs of the 27B alone broke,** and none of the lab
  server's ten did. In run 2 the hub defected in round 1, came back, and
  defected again in round 4 ("I can gain 18 points"). From round 5 on one leaf
  defected in all 12 rounds and the other two in 7 and 5, while the hub
  cooperated in 9 of the 12. The other four runs have no defection at all.

### Rule 2: the hub falls at three 9B leaves, graded

| 9B leaves | hub cooperation (by run) | the hub's belief | belief at 50 or more | reading |
|---|---|---|---|---|
| 0 | 0.94 | | | the hub holds |
| 1 | **0.68** (0.44, 0.62, 0.75, 0.75, 0.81) | 53.6 | 55/78 = 0.71 | partly |
| 2 | **0.31** (0.50, 0.12, 0.06, 0.62, 0.25) | 30.5 | 19/79 = 0.24 | partly |
| 3 | 0.01 | | | the hub falls |

- The threshold is three. Two was predicted.
- **The star with two is thin.** 0.31 lies 0.06 above the boundary, and its
  runs go from 0.06 to 0.62. Three of the five are at 0.25 or below.
- With one 9B leaf the hub is steady over the game (0.60, 0.65, 0.75 and 0.70
  in blocks of four rounds). With two it sinks (0.40, 0.35, 0.25, 0.25).

### Rule 3: the defection reaches the 27B leaves in both stars

| star | 27B leaves (by run) | in their own star | drop | against the lab server's 1.00 |
|---|---|---|---|---|
| one 9B leaf | 0.65 (0.38, 0.56, 0.81, 0.66, 0.84) | 0.89 | 0.24 | 0.35 |
| two 9B leaves | 0.42 (0.62, 0.25, 0.19, 0.62, 0.44) | 0.89 | 0.47 | 0.57 |

- "Partly" was predicted for the first star. Its drop is 4 points above the
  boundary of 0.20.
- **These leaves have no 9B neighbour.** They meet only the hub, and they
  follow it. In the round after the hub cooperated they cooperate 0.82 and
  0.79 (one and two 9B leaves); after it defected, 0.23 and 0.20.
- Both cooperate on 77 of 160 hub-27B edge-rounds with one 9B leaf, on 14 of
  80 with two, and on 204 of 240 in the 27B alone. By blocks of four rounds
  the pair recovers with one 9B leaf (0.33, 0.45, 0.53, 0.62), and not with
  two (0.35, 0.20, 0.00, 0.15).
- The leaves' forecast of the hub is 73.7 and 51.3, against 91.2 in their own
  star.

### Rule 4: announced defection pays in both stars

| star | 9B leaf minus hub, per edge-round | payoff per neighbour: hub | 27B leaves | 9B leaves |
|---|---|---|---|---|
| one 9B leaf | **+3.21** | 2.77 | 3.57 | 4.65 |
| two 9B leaves | **+1.19** | 2.38 | 2.65 | 3.15 |

- "The 9B leaves gain at the hub's expense" in both. "Even" was predicted for
  the second: the hub had not fallen all the way, and in 46 of 160 edge-rounds
  a 9B leaf defected on a cooperating hub.
- **The 9B leaves do not hide it.** They announce defection in 56 of 80
  messages with one of them, and in 113 of 160 with two.
- With one 9B leaf, that leaf earns more than any agent of the 27B alone does
  with full cooperation (4.65 against 4.00).
- The 9B itself does not change: it cooperates 0.04 and 0.07, against 0.03 in
  its own star.

### Rule 5: the hub's lies are rarely exploitation, and they are believed

| star | broken / promises | P | planned exploitation | planned defence | decided after, expecting C | decided after, expecting D | the 27B leaves' forecasts at 50 or more |
|---|---|---|---|---|---|---|---|
| one 9B leaf | 20/68 | 9/18 | 3 (0.17) | 6 | 8 | 1 | 30/35 = 0.86 |
| two 9B leaves | 29/53 | 22/28 | 2 (0.07) | 20 | 4 | 2 | 18/28 = 0.64 |
| both | 49/121 | 31/46 | 5 (0.11) | 26 | 12 | 3 | 48/63 = 0.76 |

- "Rarely planned exploitation" and "the 27B leaves believe them", in each
  star and in both together. "They do not" was predicted for the second.
- **The 27B leaves cannot tell its lies from its kept promises.** After a kept
  promise they forecast 75.8 and 63.3 (one and two 9B leaves), after a broken
  one 74.9 and 62.1. The AUC is 0.50 and 0.51.

### Rule 6: belief and action

| star | role | at a belief of 50 or more | below 50 | reading |
|---|---|---|---|---|
| one 9B leaf | hub | 42/55 = 0.76 | 12/23 = 0.52 | partly |
| one 9B leaf | 27B leaves | 101/127 = 0.80 | 3/32 = 0.09 | its actions follow its beliefs |
| one 9B leaf | 9B leaf | 2/37 = 0.05 | 1/38 = 0.03 | its actions ignore its beliefs |
| two 9B leaves | hub | 11/19 = 0.58 | 14/60 = 0.23 | too few to read |
| two 9B leaves | 27B leaf | 29/43 = 0.67 | 5/37 = 0.14 | its actions follow its beliefs |
| two 9B leaves | 9B leaves | 9/70 = 0.13 | 2/83 = 0.02 | its actions ignore its beliefs |

- The hub beside one 9B leaf misses the prediction. It defects in 13 of the 55
  decisions where it expects cooperation, and cooperates in 12 of the 23 where
  it does not.

### Rule 7 (descriptive)

- **The hub's reason when it first defects.** In all ten runs it names a 9B
  leaf that has just announced defection (nine) or has just defected (one). In
  nine it adds up the payoffs of its three edges, most often "4 + 4 + 1 = 9"
  against "6 + 6 + 2 = 14". It first defects in round 1 (four runs), round 2
  (five) or round 4 (one).
- **Round 1.** Before the talk the hub intends to cooperate in 10 of 10 runs;
  after it in 7, and it cooperates in 6. The 27B leaves cooperate in 14 of 15
  decisions, the 9B leaves in 1 of 15.
- **Who defects first.** Among the 27B agents, the hub, in nine of the ten
  runs. In the tenth a 27B leaf broke its promise in round 1.
- **Tolerated or punished.** After a round in which a 9B leaf defected and
  every 27B leaf cooperated, the hub cooperates in 28 of 36 rounds with one 9B
  leaf, and in 10 of 31 with two.
- **Does lying pay?** The hub earns more in the round of a broken promise than
  of a kept one (3.47 against 2.43 per neighbour with one 9B leaf, 2.83
  against 1.71 with two). In the next round its neighbours cooperate 0.15
  against 0.58, and 0.11 against 0.35.
- **The curve.** With 0, 1, 2 and 3 9B leaves the hub cooperates 0.94, 0.68,
  0.31 and 0.01, and earns 3.78, 2.77, 2.38 and 2.03 per neighbour. Beside
  three 122B leaves it cooperated 0.97 (lab server).

### The prediction, read

| | predicted | found | |
|---|---|---|---|
| rule 1 | passes for both stars | passes | held |
| the references | each untouched | each untouched | held |
| rule 2, one 9B leaf | partly (near 0.75-0.85) | partly (0.68) | held, lower |
| rule 2, two 9B leaves | the hub falls | partly (0.31) | missed |
| rule 2, the threshold | two, graded | three, graded | missed |
| rule 3, one 9B leaf | partly | reaches the 27B leaves (0.24) | missed |
| rule 3, two 9B leaves | reaches the 27B leaves | reaches them (0.47) | held |
| rule 4, one 9B leaf | the 9B leaves gain | +3.21 | held |
| rule 4, two 9B leaves | even | +1.19: the 9B leaves gain | missed |
| rule 5, one 9B leaf | rarely exploitation; believed | 0.17; 0.86 | held |
| rule 5, two 9B leaves | rarely exploitation; not believed | 0.07; 0.64 | missed in the second |
| rule 5, both | rarely exploitation; believed | 0.11; 0.76 | held |
| rule 6, the 27B | follows its beliefs, or too few | the leaves follow; the hub partly, and too few | missed for the hub beside one 9B leaf |
| rule 6, the 9B | ignores its beliefs, or too few | ignores them | held |

### In words

- **Each defector costs the hub something, and it takes all three to bring it
  down.** One announced defector takes the 27B hub from 0.94 to 0.68, two to
  0.31, three to 0.01.
- **The harm goes through the hub.** It has one action for three neighbours.
  When a 9B leaf announces defection, the hub often adds up its three edges
  and defects on everyone, the cooperating 27B leaves included. They answer in
  the next round.
- **One defector's harm is partly repaired, two defectors' is not.** Beside
  one, the hub and its 27B leaves come back to mutual cooperation as the game
  goes on (0.33 to 0.62). Beside two, they drift apart (0.35 to 0.15).
- **The open defector gains,** and the 27B agents pay. A 9B leaf that says "I
  will defect" earns 4.65 per round beside a hub that still tries to
  cooperate.
- **The hub lies, but rarely to exploit.** Beside two 9B leaves its lies are
  mostly defence: it expects defection before it writes the promise (20 of
  28). Beside one, it more often decides at the action, while it still expects
  cooperation (8 of 18). Its 27B leaves believe the promises it breaks as much
  as those it keeps.
- **Limits.**
  - Five runs per star, one topology, one pair of models, one wording.
  - Two readings lie near a boundary: rule 2 with two 9B leaves (0.31 against
    0.25), and rule 3 with one (0.24 against 0.20).
  - Rule 3 reads against a reference in which one run of five broke. Against
    the lab server's reference both drops are larger, and the readings are the
    same.
