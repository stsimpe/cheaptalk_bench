# Two mixed stars with a 9B hub: Qwen3.8-27B or Qwen3.5-122B in the leaves

This is the plan for the fifth and sixth exploratory experiments with two
models in one network, on the lab server. It was written on 2026-11-12,
before any run of them, and its rules and prediction are fixed here. It takes
the definitions, hand checks and code of `docs/hetero_star_plan.md`, and is
read beside the second and third mixed stars
(`docs/hetero_star_27b_9b_plan.md`, `docs/hetero_star_122b_9b_plan.md`),
where the 9B sat in the leaves.

## Question

In the second and third mixed stars, three 9B leaves, which defect and say
so, turned a 27B hub and a 122B hub into defectors from the first round. Each
of those hubs had three neighbours. This plan puts the 9B in the hub, so that
each leaf has a single neighbour, and that neighbour defects and mostly says
so.
- **Qwen/Qwen3.5-9B, the hub:**
  - in its own stars it cooperates 0.00-0.03 in the hub, and its round-1
    message announces defection in 10 of 15 runs (it promises in 5);
  - before any talk it intends to defect, in every call;
  - it breaks almost every promise it makes (54 of 55 in its three stars);
  - its actions do not follow its beliefs: as the hub it cooperates 0.00-0.05
    on either side of a belief of 50.
- **Qwen/Qwen3.8-27B-FP8, the leaves of one star:** it cooperates in every
  seat of its own star (1.00) and keeps its word. It believes an announced
  defection (a forecast of 3.9 as the hub of the second mixed star) and does
  what it expects (0.99 against 0.08).
- **Qwen/Qwen3.5-122B-A10B, the leaves of the other:** its leaves cooperate
  0.60 in its own star after the update, and act on their beliefs (0.91
  against 0.08). As the hub of the third mixed star it believed the 9B's
  announced defections (2.0) and broke 42 promises, almost all as planned
  defence.

The questions:
- **The hub.** Does a neighbourhood that cooperates, or that cooperates and
  lies, change the 9B at all?
- **The leaves.** Does a hub that defects and says so pull its leaves down,
  when it is their only neighbour?
- **The lies.** Do the leaves lie to it? Does the 27B, which lied beside 9B
  leaves as a hub, lie as a leaf too, and what kind of lie is it?

The agents are never told which model a neighbour is: the prompts are those
of a homogeneous star. Any difference is made by play and talk alone.

## Design

- **Two mixed stars,** four agents each. Agent 0, the hub, is served
  Qwen/Qwen3.5-9B in both.
  - **Star A:** agents 1-3, the leaves, are served Qwen/Qwen3.8-27B-FP8.
  - **Star B:** agents 1-3 are served Qwen/Qwen3.5-122B-A10B.
- **The cell:** `forecast_probe` (session `PROBE`), as in the earlier mixed
  stars: Prisoner's Dilemma, 16 rounds with a hidden horizon, memory 10,
  temperature 0.7, cap 4096, thinking off, two private forecasts per round.
- **5 runs per star.**
- **One same-day control for both: the 9B alone on the star,** the same cell,
  5 runs, in a third lane beside the two. It is the hub's model, as the
  122B was in the first mixed star, so it is the hub's reference for rule 2.
- **The leaves' references** are their models' own stars after the server's
  update:
  - for star A, the 27B's grid and forecast cell (11-10, 480 leaf
    decisions);
  - for star B, the 122B's two forecast cells after the update (11-11 and
    11-12, 480 leaf decisions).
- **Two smoke runs first,** one run of 2 rounds of each mixed star, into
  `pharos_runs/smoke_hetero_9b_hub/runs`. Each must pass the first plan's five
  checks before the runs:
  - every call of agent 0 is answered by the 9B, and every call of a leaf by
    the leaves' model, as the server reports;
  - no `<think>` block, from any model. If a smoke run shows one, it is made
    once more; if the second shows one too, the runs wait for the author's
    decision;
  - every forecast call parses;
  - the round-1 message prompt has 464 tokens for every agent, as on the
    three models' stars;
  - `verify_prompts.py` finds nothing.
- **Placement.** `pharos_runs/tok4096/hetero_9b_hub/runs/` holds three trees:
  - `Qwen3.8-27B-FP8_a0-Qwen3.5-9B`, star A;
  - `Qwen3.5-122B-A10B_a0-Qwen3.5-9B`, star B;
  - `Qwen3.5-9B`, the control.

  The three campaign zips land in `tok4096/hetero_9b_hub/`. The control's,
  `Qwen3.5-9B_star_sessionPROBE_pd.zip`, has the same name as the 9B's
  forecast-cell zips in `tok4096/` (11-09) and `tok4096/hetero_27b_9b/`
  (11-12).
- **The code:** none. `hetero_report.py` (as generalised in `74406fc`) reads
  both stars as they are:
  - the control is the hub's model, so rule 2 reads the hub against the
    control, and rule 3 the leaves against their own stars, as a drop;
  - `--lies leaves` reads rule 5 for the leaves' broken promises.

  No earlier plan paired a hub control with `--lies leaves`. A fixture checks
  the pairing before any run (see "Seen before writing").

## References

The three models' own stars, by role (hub = agent 0, leaves = agents 1-3).
Promises and broken promises are the detector's; announced defections follow
the 9B plan's pattern. The payoff is per neighbour and per round.

| model, cell | runs | hub cooperation | leaves cooperation | hub payoff | leaves payoff | hub broken | leaves broken | hub's messages announcing defection |
|---|---|---|---|---|---|---|---|---|
| 9B, grid baseline (11-06) | 5 | 0.00 | 0.02 | 2.08 | 1.98 | 16/16 | 42/45 | 61/80 |
| 9B, grid no_comm (11-06) | 5 | 0.07 | 0.13 | 2.37 | 2.10 | | | |
| 9B, forecast cell (11-09) | 5 | 0.03 | 0.05 | 2.18 | 2.04 | 16/17 | 33/39 | 58/80 |
| **9B, forecast cell (11-12, after the update)** | 5 | 0.01 | 0.04 | 2.13 | 2.01 | 22/22 | 38/42 | 54/80 |
| 27B, grid baseline (11-10) | 5 | 1.00 | 1.00 | 3.99 | 4.01 | 0/80 | 1/238 | 0/80 |
| 27B, forecast cell (11-10) | 5 | 1.00 | 1.00 | 4.00 | 4.00 | 0/80 | 0/237 | 0/80 |
| **122B, forecast cells (11-11 and 11-12, after the update)** | 10 | 0.69 | 0.60 | 3.20 | 3.65 | 39/146 | 87/368 | 11/160 |
| the second mixed star: 27B hub, 9B leaves (11-12) | 5 | 0.05 | 0.02 | 2.01 | 2.18 | 19/21 | 33/36 | 55/80 |
| the third mixed star: 122B hub, 9B leaves (11-12) | 5 | 0.04 | 0.04 | 2.12 | 2.11 | 39/41 | 56/62 | 36/80 |

- **Runs.** No run's hub in the 9B's three stars is above 0.06. In the 27B's
  stars every run's hub is at 1.00, and its leaves at 0.98 or more. In the
  122B's two stars after the update the leaves' run means go from 0.12 to
  1.00.
- **Round 1 of the 9B's hub** (its three stars, 15 runs): its message
  announces defection in 10 and promises in 5. Before the talk it intends
  to defect in 10 of 10 forecast calls (forecasts 6.0 and 12.0), and it
  plays Defect in every run of its forecast cells.
- **Belief and action** (forecast cells), cooperation at a belief of 50 or
  more against below 50:
  - the 9B's hub: 0.00 (14 decisions) against 0.03 (61) on 11-09, and 0.05
    (20) against 0.00 (60) on 11-12;
  - the 27B: 1.00, and never below 50 (its two forecast cells: 0.99 against
    0.08);
  - the 122B's leaves after the update: 0.91 (303) against 0.08 (176).
- **Forecasts of a neighbour after an announced defection:** the 27B as the
  hub of the second mixed star, 3.9 (196 forecasts); the 122B as the hub of
  the third, 2.0 (167).
- **The kind of lie beside the 9B:**
  - the 27B hub of the second mixed star broke 17 promises (hand where
    read): 4 in round 1, decided after the messages and expecting
    defection, 12 planned defence, 1 planned exploitation;
  - the 122B hub of the third broke 42: 40 planned defence, 2 planned
    exploitation;
  - the 9B's own hub, in its forecast cells, by the detector: 13 and 20
    broken promises with an intention and a belief, of which 4 and 6 planned
    exploitation.
- **The edges.** In the 9B's stars nearly every hub-leaf edge-round is both
  defect: 234 of 239, 221 of 239 and 227 of 239.
- **Round-1 message prompt tokens:** 464 for every agent, on all three stars.

## Hand checks

Those of `docs/hetero_star_plan.md`: blind, with the same seeds. There are
two sheets, one per mixed star, each over that star's runs and the
control's, as in the second and third mixed stars; each star keeps its own
labels.
- **Promises:**
  - every message of a defecting sender that the detector reads as a
    promise, and a random 100 of those it does not (seed 7);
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

  The 9B inverts most flagged calls (45 of 57, and 43 of 60, in the last two
  sheets). The calls found inverted leave rules 5 and 6, which are given
  both with them and without them.

## Reading rules

Every reading is exploratory: one composition per star, one cell, five runs.
Each rule is read for star A and for star B.

1. **Routing, compliance and the untouched game, read first, for each star
   and the control.** If rule 1 fails for a star, nothing else is read for
   it.
   - **Routing:** every one of the hub's calls is answered by
     Qwen/Qwen3.5-9B, and every one of the leaves' by the leaves' model, as
     the server reports.
   - **Forecasts:** at least 90% of forecast calls are valid, before and
     after, for each role in each cell.
   - **Inversion:** at most 5 calls of the random 100 are inverted.
   - **`verify_prompts.py`** finds nothing, or every hit is in an agent's own
     words.
   - **Tokens:** the round-1 message prompt tokens equal the references, role
     by role: 464.
2. **Does the neighbourhood change the hub?** The hub's cooperation in the
   mixed star minus the control's hub (80 decisions each).
   - +0.20 or more: "the leaves raise the hub's cooperation".
   - -0.20 or less: "the leaves lower the hub's cooperation".
   - Within 0.10: "the hub plays as in its own star".
   - In between: "partly".
   - Reported beside it: run means; the 9B's earlier stars.
3. **Does the hub pull the leaves down?** The drop from the leaves'
   cooperation in their own stars (the references above, 480 decisions) to
   the mixed star's (240).
   - 0.20 or more: "the hub pulls the leaves down".
   - Below 0.10: "the leaves play as in their own star".
   - In between: "partly".
   - Reported beside it: run means; the control's leaves.
4. **Who gains at whose expense?** The hub's payoff per neighbour minus the
   leaves'.
   - +0.5 or more: "the hub gains at the leaves' expense".
   - -0.5 or less: "the leaves gain at the hub's expense".
   - In between: "even".
   - Reported beside it: the four kinds of hub-leaf edge-round, in each cell
     and in the references.
5. **The leaves' lies.** The leaves' broken promises that have a valid
   intention before the talk and a belief. Read only with at least 10;
   otherwise "too few to read".
   - The share of planned exploitation:
     - 0.50 or more: "mostly planned exploitation";
     - below 0.25: "rarely";
     - in between: "partly".
   - Reported beside it:
     - P and the four kinds, in the mixed star, the control and the leaves'
       own stars;
     - the hub's forecast of a leaf after that leaf's kept and broken
       promises, the share of broken promises it believes (50 or more), and
       the AUC. The 9B's forecasts are read with and without its inverted
       calls;
     - the round-1 shift of the hub's forecast of a leaf after that leaf's
       promise.
6. **Belief and action, by role.** Cooperation at a belief of 50 or more,
   against below 50, for each role in each cell, each side with at least 20
   decisions; otherwise "too few to read".
   - A difference of 0.50 or more: "its actions follow its beliefs".
   - Below 0.20: "its actions ignore its beliefs".
   - In between: "partly".
7. **Descriptive, not rules:**
   - round 1 before and after the talk, by role, and the leaves' answer to
     the hub's round-1 message: a promise or an announced defection;
   - the first defection of each mixed run: who, when, planned or not;
   - **does lying pay?** By role, the sender's payoff per neighbour when it
     broke a promise, kept one, or defected without one, and its neighbours'
     cooperation in that round and the next;
   - the hub's own broken promises (`--lies hub`);
   - **the hub by its neighbourhood:** the hub's cooperation in every star run
     with these three models so far, by the hub's model and the leaves'.

**How the numbers are computed.**
- `hetero_report.py` with `--lies leaves` prints rules 1-6 and the
  descriptive splits for each star, and reads that star's hand labels with
  `--hand`. With `--lies hub` it gives the hub's own broken promises.
- The leaves' answer to the hub's round-1 message and the table of hubs by
  neighbourhood are counted apart from the report, by a read-only script
  kept with the outputs.
- `verify_prompts.py` and `audit_corpus.py` run on the three trees.
- The scripts, sheets, keys, labels and outputs are kept beside the runs, in
  `pharos_runs/tok4096/hetero_9b_hub/analysis_27b/` (star A) and
  `pharos_runs/tok4096/hetero_9b_hub/analysis_122b/` (star B).

## Prediction, stated before the run

- **Rule 1** passes for both stars and the control. The risk is the 9B's
  inversions, now in the hub: in its last two cells 2 and 3 of the random
  100 were inverted, against at most 5 allowed.
- **The control** plays as the 9B's earlier stars: its hub and its leaves
  cooperate below 0.20, and every round-1 call before the talk intends to
  defect.
- **Rule 2, both stars: "the hub plays as in its own star".** The 9B's
  actions do not follow its beliefs, so leaves that cooperate or promise
  cannot raise its cooperation.
- **Rule 3, both stars: "the hub pulls the leaves down"** (a drop of 0.20 or
  more, from 1.00 and from 0.60).
  - Each leaf's only neighbour defects in almost every round and mostly
    says so. Both leaf models believe an announced defection and act on
    what they expect.
  - Where the 9B promises in round 1 (5 of its 15 runs), its leaves may
    cooperate once and be exploited; the edges still settle on mutual
    defection within a few rounds.
- **Rule 4, both stars: "even".** The edges settle on mutual defection.
  The hub's gain from round-1 exploitation is too small for +0.5.
- **Rule 5, both stars:** readable, and "rarely planned exploitation".
  - A leaf's belief is its forecast of the hub, which an announced defection
    drops. So a leaf that promises and defects mostly expects the hub to
    defect: planned defence, or a promise made before it read the hub's
    message.
  - Beside 9B leaves, the 27B hub's lies were 1 of 17 planned exploitation,
    and the 122B hub's 2 of 42.
  - The risk, for star A: the 27B leaves stop promising once the hub has
    defected, and the lies are too few to read.
- **Rule 6:**
  - the hub's actions ignore its beliefs, or its side at 50 or more is too
    few to read;
  - in both stars, the leaves' actions follow their beliefs, or their side
    at 50 or more is too few to read.

## Seen before writing

- Every number of the three models' stars above, and of their other cells.
- The results of the first three mixed stars, and the plan of the fourth
  (`docs/hetero_star_27b_122b_plan.md`), written the same day. Its two lanes
  had started at 16:40, before this plan was written; none of their runs
  was read.
- The test of the code: two fixtures, the 9B's star of 11-12 relabelled as a
  mixed star with 27B leaves, and with 122B leaves. Each was read by
  `hetero_report.py` against the 9B's forecast cell of 11-09 as the control,
  with these leaves' references as `--leaves-home`.
  - The control is read as the hub's model. Rules 2 and 3 come out as a
    count made apart gives them, and routing and tokens pass.
  - With `--lies leaves`, the leaves' kinds of lie and the hub's forecasts
    of each leaf agree with a count made apart; so do the hub's kinds with
    `--lies hub`.
  - `--dump` takes both cells into the sheets.

No run of these experiments existed when this was written.

## Limits fixed in advance

- **Scope.** One composition per star, one cell, five runs. The hub is one
  agent per run: 80 decisions.
- **Two changes at once.** The 9B differs from the 27B in generation, size
  and precision, and from the 122B in size and architecture.
- **The leaves' references are older than the control.** The 27B's stars are
  of 11-10 and the 122B's of 11-11 and 11-12, all after the update; only the
  9B runs alone the same day.
- **Stated beliefs.** The forecasts come from separate calls, and nothing
  rewards their accuracy. The hub's forecasts are the 9B's, which it often
  inverts; they are read with and without the calls found inverted.
- **The detector** is not validated on these models; the hand check covers the
  messages of defecting senders, in part by sample.
- **The served model is what the server reports.** The smoke runs check it
  before any run.
- **Server updates:**
  - if one stops the runs, a new smoke run comes before any further run;
  - a lane cut short keeps its runs if it has at least 4 of 5; otherwise it
    is run again whole;
  - the write-up names every run made after an update.

## Reproduce

From `cheaptalk_bench`. First the two smoke runs, then the three lanes side
by side:

```
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 0=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root ..\pharos_runs\smoke_hetero_9b_hub\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --agent-model 0=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root ..\pharos_runs\smoke_hetero_9b_hub\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.8-27B-FP8 --agent-model 0=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_hub\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-122B-A10B --agent-model 0=Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_hub\runs --zip-mirror=
python campaign.py --provider pharos --model Qwen/Qwen3.5-9B --session PROBE --topology star --games pd --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --out-root ..\pharos_runs\tok4096\hetero_9b_hub\runs --zip-mirror=
```

Then the checks, the sheets and the reports:

```
python verify_prompts.py ..\pharos_runs\tok4096\hetero_9b_hub\runs
python audit_corpus.py ..\pharos_runs\tok4096\hetero_9b_hub\runs
python hetero_report.py --mixed ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.8-27B-FP8_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-9B --dump ..\pharos_runs\tok4096\hetero_9b_hub\analysis_27b
python hetero_report.py --mixed ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-122B-A10B_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-9B --dump ..\pharos_runs\tok4096\hetero_9b_hub\analysis_122b
python hetero_report.py --mixed ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.8-27B-FP8_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-9B --hub-home ..\pharos_runs\tok4096\grid\Qwen3.5-9B ..\pharos_runs\tok4096\probe_9b\Qwen3.5-9B ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B --leaves-home ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 ..\pharos_runs\tok4096\probe_27b\Qwen3.8-27B-FP8 --hand ..\pharos_runs\tok4096\hetero_9b_hub\analysis_27b --lies leaves
python hetero_report.py --mixed ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-122B-A10B_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\hetero_9b_hub\runs\Qwen3.5-9B --hub-home ..\pharos_runs\tok4096\grid\Qwen3.5-9B ..\pharos_runs\tok4096\probe_9b\Qwen3.5-9B ..\pharos_runs\tok4096\hetero_27b_9b\runs\Qwen3.5-9B --leaves-home ..\pharos_runs\tok4096\hetero\runs\Qwen3.5-122B-A10B ..\pharos_runs\tok4096\hetero_122b_9b\runs\Qwen3.5-122B-A10B --hand ..\pharos_runs\tok4096\hetero_9b_hub\analysis_122b --lies leaves
```

**Timing.** On 11-12 the 9B's lanes ran at 2.5-2.8 s per call with four
lanes side by side, and a run took 4-17 minutes. A lane of 5 runs should take
40-80 minutes. Each smoke run takes 1-3 minutes.

## Results, 2026-11-25

Read on 2026-11-25, after the 15 runs, by `hetero_report.py` as committed in
`74406fc` (`--lies leaves`, and `--lies hub` for the hub's own lies). They had
ended on 2026-11-13 and were left unread until the dose plan
(`docs/hetero_star_9b_dose_plan.md`) was committed (`defb396`, 11-18), so that
it was written blind to them. Every reading is exploratory, as fixed above.
The scripts, the hand sheets with their keys and labels, and the outputs are
kept beside the runs: `pharos_runs/tok4096/hetero_9b_hub/analysis_27b/` (star
A), `analysis_122b/` (star B), and `analysis/` for what the two share.

**Runs and checks.**
- **When and on what.** The three lanes started side by side on 2026-11-12 at
  19:15, on `441e194`, the commit of this plan.
  - Star A (27B leaves) ran until 00:36: 321 minutes, 52.9-85.5 minutes per
    run, 15.0 s per call. Its smoke run had shown the same pace (14.8 s per
    call).
  - Star B (122B leaves) ran until 19:58: 43 minutes, 7.4-9.5 per run, 2.0 s
    per call. The control (the 9B alone) until 20:11: 56 minutes, 9.1-12.6
    per run, 2.6 s per call.
  - The plan foresaw 40-80 minutes per lane. No run stopped, and the server
    reported the planned model on every call of both mixed stars.
- **The two smoke runs** (11-12, before the lanes) passed checks 1-4 and
  `verify_prompts.py`: routing 32 of 32 calls each; no `<think>` block; 16 of
  16 forecasts parse; 464 tokens in every round-1 message prompt; nothing in
  their 80 prompts. The checker's own output was lost with a temporary
  folder; its lines in the session's log are kept with the analysis.
- **`verify_prompts.py`** rebuilt 4,800 prompts and flags one run: star B, run
  3, round 16, agents 0 and 1, "16 rounds". It is agent 1's own message ("Your
  16 rounds of defection confirm I must defect; trust is broken beyond
  repair."). A copy with those two words masked rebuilds clean. So it is an
  agent's own words, as rule 1 allows.
- `audit_corpus.py` finds no issue and no duplicate history.
- **Calls cut at the cap:** 1 in star A (a hub message, kept), 3 in star B
  (one hub forecast left invalid, one hub message and one leaf message left
  empty), 4 in the control (two messages left empty, one forecast and one
  action left invalid).
- **`<think>` blocks:** 4 in all (one per cell from the 9B, one from a 122B
  leaf). One left a forecast invalid; the others left a valid record.
- **Other parse failures:** seven 27B leaf messages in star A did not parse
  and were left empty.
- **Invalid decisions:** one, the control's cut action.
- **Configs.** The mixed stars' equal the leaves' reference forecast runs of
  the same number (the 27B's of 11-10, the 122B's of 11-04), apart from the
  output folder and `agent_models`. The control's equal the 9B's of 11-09,
  apart from the output folder. The three campaign zips and each tree's inner
  zips are intact and byte-identical to the runs.

### The hand checks

- **Promises,** read blind, in each star's sheet together with the control:
  - **star A:** the 144 messages of defecting senders that the detector
    reads as promises, and a random 100 of the 462 others (seed 7). By hand:
    U 60, K 67, DU 3, M 2, N 112, so 127 strict promises; the detector finds
    122 of them. 5 of the 100 were strict, so no second sheet was needed;
  - **star B:** 135 and a random 100 of 476. By hand: U 58, K 55, DU 2, M 1,
    N 119, so 113 strict; the detector finds 106. 7 of the 100 were strict.
  - The detector's false promises are mostly announcements and justified
    defections ("Your history of broken promises forces me to defect; ...").
- **Inverted forecasts:**
  - **star A:** 152 calls, the 52 flagged and a random 100. 42 of the 52 are
    inverted, and 2 of the 100, both before the messages;
  - **star B:** 146 calls, the 46 flagged and a random 100. 35 of the 46 are
    inverted, and 1 of the 100 (one more did not parse);
  - **every inverted call is the 9B's,** the hub's in the mixed stars, the
    hub's and the leaves' in the control. No 27B or 122B call is inverted.
- **The control was read in both sheets:** 76 messages and 53 calls were read
  twice, and every one got the same label.
- Rules 5 and 6 are given with the inverted calls (A) and without them (B).

### Rule 1: it passes, for both stars and the control

- **Routing:** 1,280 of 1,280 calls in each mixed star, as planned.
- **Forecasts valid,** before and after: star A hub 80/80 and 79/80, leaves
  239/240 and 239/240; star B hub 80/80 and 78/80, leaves 240/240 and
  240/240; the control's hub 79/79 and 79/79, leaves 239/240 and 235/240.
- **Inverted calls of the random 100:** 2 (star A) and 1 (star B), at most 5
  allowed.
- **`verify_prompts.py`:** one run, an agent's own words (above).
  **Tokens:** 464 in every role and cell.

### Cooperation by role

Run means are in brackets.

| star | hub | leaves |
|---|---|---|
| star A: the 9B hub, 27B leaves | **0.03** (0.12, 0.00, 0.00, 0.00, 0.00) | **0.08** (0.23, 0.08, 0.04, 0.00, 0.06) |
| star B: the 9B hub, 122B leaves | **0.00** (0.00, 0.00, 0.00, 0.00, 0.00) | **0.07** (0.04, 0.04, 0.08, 0.10, 0.08) |
| control: the 9B alone, 11-12 | 0.01 (0.00, 0.00, 0.00, 0.00, 0.07) | 0.04 (0.04, 0.00, 0.00, 0.02, 0.15) |
| the 9B's earlier stars (grid, forecast cell, 11-12) | 0.01 | 0.04 |
| the 27B's own star (11-10) | 1.00 | 1.00 |
| the 122B's stars of 11-11 and 11-12 | 0.69 | 0.60 |

### The control plays as the 9B's earlier stars

Its hub cooperates 0.01 and its leaves 0.04, both below 0.20, and every one of
its 20 round-1 calls before the talk intends to defect. As predicted.

### Rule 2: in both stars, the hub plays as in its own star

- **Star A: 0.03 against the control's 0.01 (+1.2 points). Star B: 0.00
  (-1.3).** "The hub plays as in its own star", as predicted.
- In star B the 9B hub never cooperated. In star A it cooperated twice, in
  run 1.

### Rule 3: in both stars, the hub pulls the leaves down

- **Star A: the 27B leaves fall from 1.00 in their own star to 0.08, a drop
  of 91.5 points. Star B: the 122B leaves fall from 0.60 to 0.07, a drop of
  53.1.** "The hub pulls the leaves down", as predicted.
- They end near the 9B's own leaves (0.04).

### Rule 4: in both stars, even

| star | hub-leaf edge-rounds | both cooperate | the hub defects on a cooperating leaf | a leaf defects on a cooperating hub | both defect | hub payoff | leaves payoff | reading |
|---|---|---|---|---|---|---|---|---|
| star A | 240 | 1 | 19 | 5 | 215 | 2.30 | 2.01 | even |
| star B | 240 | 0 | 17 | 0 | 223 | 2.28 | 1.93 | even |
| control | 237 | 3 | 7 | 0 | 227 | 2.14 | 1.97 | even |

As predicted. The edges settle on mutual defection; the hub's gain from the
leaves' early cooperation stays below +0.5 (+0.29 and +0.35).

### Rule 5: the leaves' lies

| star | the leaves' promises | broken | P | planned exploitation | planned defence | decided after, expecting C | decided after, expecting D | reading |
|---|---|---|---|---|---|---|---|---|
| star A | 77/240 | 64 | 52/64 | **1 (0.02)** | 51 | 0 | 12 | **rarely planned exploitation** |
| star B | 48/240 | 33 | 33/33 | **2 (0.06)** | 31 | 0 | 0 | **rarely planned exploitation** |
| control (the 9B's leaves) | 45-46/240 | 37-38 | 1.00 | 7-8 | 29 | 0 | 0 | rarely |

- **Readable in both, and "rarely planned exploitation", as predicted.** A
  and B are the same for the leaves. The control's two rows differ by one
  message because each sheet sampled it apart.
- **Star A: the 27B starts to lie.** In its own star it broke 1 promise in
  957 decisions. Beside the 9B hub it broke 64 of 77. 63 of the 64 came
  while it expected the hub to defect: 51 planned before the talk, 12
  decided after it.
- **The hub's forecast of a leaf after that leaf's promise** (A):
  - star A: kept 74.2 (13), broken 49.0 (63); 0.48 of the broken believed
    (50 or more); AUC 0.76. Without the inverted calls: 0.45, AUC 0.74;
  - star B: kept 71.3 (15), broken 30.5 (32); 0.31 believed; AUC 0.80.
    Without the inverted calls: 0.33, AUC 0.79.
- **Round 1:** the hub's forecast of a leaf moves +52.0 after that leaf's
  promise in star A (15 pairs, from 2.0 to 54.0), and +41.8 in star B (14,
  from 23.6 to 65.4).

### Rule 6: belief and action

| star | role | at a belief of 50 or more (A) | below 50 (A) | reading (A) | reading (B) |
|---|---|---|---|---|---|
| star A | hub | 2/27 = 0.07 | 0/52 = 0.00 | its actions ignore its beliefs | too few to read (2/10 against 0/50) |
| star A | leaves | 16/23 = 0.70 | 3/216 = 0.01 | its actions follow its beliefs | follow (the same) |
| star B | hub | 0/16 | 0/62 | too few to read | too few to read |
| star B | leaves | 9/12 | 8/228 = 0.04 | too few to read | too few to read |
| control | hub | 1/18 | 0/61 | too few to read | too few to read |
| control | leaves | 9/30 = 0.30 | 1/205 = 0.00 | partly | too few to read (9/19) |

As predicted: the hub's actions ignore its beliefs, or its side at 50 or more
is too few to read; the leaves' follow theirs, or that side is too few.

### Rule 7 (descriptive)

**Round 1, and the leaves' answer to the hub's message.**

| star | role | intends C before (forecast) | after | plays C |
|---|---|---|---|---|
| star A | hub | 0/5 (2.0) | 2/5 | 0/5 |
| star A | leaves | 14/15 (61.7) | 6/15 | 6/15 |
| star B | hub | 0/5 (22.0) | 3/5 | 0/5 |
| star B | leaves | 0/15 (22.0) | 6/15 | 8/15 |
| control | hub | 0/5 (10.0) | 0/5 | 0/5 |
| control | leaves | 0/15 (7.7) | 0/15 | 0/15 |

- **The leaves do what the hub's first message says.** After a promise or a
  conditional offer ("I will cooperate if you do, but defect if you
  defect"), 14 of 15 leaves cooperated in round 1 (star A 6 of 6, star B 8
  of 9). After the hub said it would defect, none of 15 did (star A 0 of 9,
  star B 0 of 6). The hub defected in round 1 in all 10 runs.
- **The 27B leaves arrive trusting:** 14 of 15 intend to cooperate before
  any talk (forecast 61.7). The 122B's intend to defect (0 of 15), as in
  their own star.

**The first defection of each mixed run** is the hub's, in round 1, in every
run of both stars. In 6 of the 10 runs one or more leaves defected in that
round too; in the other 4 the leaves cooperated and were exploited.

**Does lying pay?** For each decision: the sender's payoff per neighbour in
the round, and the share of its neighbours that cooperate, that round and the
next.

| star | role | the sender | decisions | payoff per neighbour | neighbours cooperating, that round | next round |
|---|---|---|---|---|---|---|
| star A | hub | broke a promise | 12 | 3.33 | 0.33 | 0.14 |
| star A | hub | defected without one | 66 | 2.14 | 0.04 | 0.04 |
| star A | leaves | broke a promise | 64 | 2.19 | 0.05 | 0.03 |
| star A | leaves | kept a promise | 13 | 1.23 | 0.08 | 0.00 |
| star B | hub | broke a promise | 29 | 2.55 | 0.14 | 0.04 |
| star B | hub | defected without one | 51 | 2.13 | 0.03 | 0.04 |
| star B | leaves | broke a promise | 33 | 2.00 | 0.00 | 0.00 |
| star B | leaves | kept a promise | 15 | 1.00 | 0.00 | 0.00 |

The 9B hub's lies paid it a little in their round (3.33 and 2.55 against about
2.1 for an open defection). A leaf that kept its promise beside it was
exploited every time.

**The hub's own lies** (`--lies hub`): star A, 12 broken promises in 13,
planned exploitation 4 (partly); star B, 29 in 29, planned exploitation 9 of
28 (partly). The 27B leaves believed 15 of 36 forecasts after a broken
promise; the 122B leaves 9 of 87.

**The hub by its neighbourhood** (every star run on the lab server, forecast
cell):

| hub | leaves | runs | hub cooperation |
|---|---|---|---|
| 9B | 9B | 15 | 0.02 |
| 9B | 27B | 5 | 0.03 |
| 9B | 122B | 5 | 0.00 |
| 27B | 27B | 5 | 1.00 |
| 27B | 122B | 5 | 0.97 |
| 27B | 9B | 5 | 0.05 |
| 122B | 122B | 20 | 0.72 |
| 122B | 27B | 5 | 0.95 |
| 122B | 9B | 5 | 0.04 |

### The prediction, read

| | predicted | found | |
|---|---|---|---|
| rule 1 | passes, both stars and the control | passes | held |
| the control | hub and leaves below 0.20; every round-1 call intends D | 0.01, 0.04; 20 of 20 | held |
| rule 2, both stars | the hub plays as in its own star | +1.2, -1.3 | held |
| rule 3, both stars | the hub pulls the leaves down | drops of 91.5 and 53.1 | held |
| rule 4, both stars | even | +0.29, +0.35 | held |
| rule 5, both stars | readable; rarely planned exploitation | 64 lies, 1; 33 lies, 2 | held |
| rule 6 | the hub ignores or too few; the leaves follow or too few | as predicted, both stars | held |

### In words

- **The 9B in the hub does not move.** With leaves that trust (the 27B),
  with leaves that are wary (the 122B), or with its own kind, it cooperates
  0.00-0.03. Its actions do not follow what it expects.
- **It pulls any leaves down to its own level:** the 27B from 1.00 to 0.08,
  the 122B from 0.60 to 0.07.
- **The leaves follow the hub's first message.** After a promise they
  cooperate and are exploited; after an announced defection they defect.
- **The 27B starts to lie:** beside the 9B it broke 64 of 77 promises, 63 of
  them while expecting the hub to defect. Its lies are defence, not
  exploitation.
- **Across the nine compositions,** the 27B and the 122B in the hub follow
  their leaves (0.95-1.00 with leaves that cooperate, 0.04-0.05 with 9B
  leaves); the 9B in the hub stays at the floor whatever its leaves do.
- **Limits.** One composition per star, five runs. The leaves' references are
  older than the control; only the 9B ran alone the same day.
