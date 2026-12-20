# The Stag Hunt beside the Prisoner's Dilemma: the lab server's experiments played again

*Written on 2026-12-07, after the runs and before any of them was read.* The
queue `run_queue_sh.py` ran these cells from 2026-12-03 22:54 to 2026-12-06
12:33, before this plan existed. Nothing of them has been opened: the queue
counted their run files (5 of 5 in every cell) and logged its own commands,
and that is all. The Stag Hunt grids, the Stag Hunt liar on the line
(`docs/line_n8_liar_sh_plan.md`) and every Prisoner's Dilemma reading were
read before writing. So the predictions below are written knowing how the
122B plays the Stag Hunt in general, but not how it played these cells.

## Question

Every Prisoner's Dilemma experiment on the lab server found something about
the 122B's talk and its lies: the private intention that removes
forgiveness, lies seen through by their history, team talk as empty words, a
liar that harms wherever it sits, and a competitive frame whose harm runs
through the writer. Which of these findings survive when the same cells are
played as a Stag Hunt?

The Stag Hunt changes one thing that matters for each of them. Betraying a
Stag hunter pays 4 instead of 6, so exploitation never pays within the
round; defending against an expected Hare still pays (2 against 1). The
122B's Stag Hunt liar on the line kept 81% of its promises where its
Prisoner's Dilemma twin kept 15% (14/72 broken against 68/80), and its
victims did not suffer. The general expectation follows from that: what
rested on the temptation to defect fades, and what rests on talk as
coordination stays.

## Design

The cells are the Prisoner's Dilemma commands as they ran (TRACK_RECORD and
the plans' "Reproduce"), argument for argument, with `--games sh` and new
output folders under `pharos_runs/tok4096/sh/`. Qwen/Qwen3.5-122B-A10B, five
runs a cell, 16 rounds, cap 4096, T 0.7, the hidden horizon as always.

| experiment | Prisoner's Dilemma original | Stag Hunt cells (folder under `tok4096/sh/`) |
|---|---|---|
| A. where the liar sits | `docs/liar_where_plan.md`, ran 2026-12-02, read 12-03 | `liar_where/runs`: star liar, star natural, clique liar, clique natural (eight agents, forecasts) |
| B. the private intention | `docs/private_intent_plan.md`, 2026-11-03, with its same-day control | `intent/runs`: star, cycle, clique; `intent_control/runs`: cycle, clique |
| C. the LLM sources on the line | `docs/line_n8_plan.md` (2026-11-25); the line of six, `docs/manipulator_plan.md` (2026-11-02) | `line_n8/runs` and `line_n6/runs`: the natural line, the manipulator, the competitive and the team source at agent 0 |
| D. the forecast cells of four | `docs/forecast_probe_plan.md` (11-04), `docs/forecast_team_plan.md` (11-05), `docs/qwen35_122b_competitive_plan.md` (11-25) | `probe/runs`, `probe_team/runs`, `probe_comp/runs`: star, cycle, clique |
| E. the harm source | TRACK_RECORD, "Harm source and the two routes of ordinary talk" (2026-10-29 -> 11-05) | `harm_source/runs`: the five star cells and the clique's competitive writer |

Thirty cells, 160 runs. The scripted sources on the same lines have their own
plan (`docs/sh_sources_plan.md`); experiment C uses their scripted liar as a
reference, as the Prisoner's Dilemma line did.

**Not here.** The same queue holds 24 cells of the 27B and the 9B: their
lines of eight, their forecast cells and the six mixed stars. Neither model
answered while the queue ran, and on 2026-12-06 the server no longer listed
the 27B. If they run, a dated note gives their predictions before they run,
written knowing this plan's reading, and they are read by these rules. Not
run at all: the clique of six (no committed plan), and a drift control.

**How they ran.** Four workers on one shared list, one cell each at a time.
The server was slow from 2026-12-03 23:55 to 2026-12-05 (the four cells of A
took 29-38 hours each) and at night; the cells are otherwise as their
originals. No smoke runs: rule 1 is read first, and a cell that fails it runs
again whole, once, with its first runs kept and named.

## The reports, committed before any reading

- **A:** `liar_where_report.py --game sh`. Stag and Hare are read as Cooperate
  and Defect, a promise is `intent_report.promise` with the game `sh`, the
  round-1 message prompt has one token fewer (463 on the star, 436 on the
  clique, as in the Stag Hunt grids of eight), and the references are the
  Stag Hunt grids of eight and the Stag Hunt line of 2026-11-30.
- **B:** `intent_report.py` and **D:** `forecast_report.py`, unchanged: both
  already read either game. `forecast_report.py` now names the game's own
  other action in its R4 lines (Hare, not Defect); its Prisoner's Dilemma
  output is unchanged.
- **C:** `line_report.py --game sh`. Stag is cooperation, and a signal is a
  message that `intent_report.promise` reads as advocating Stag, broken when
  its sender hunts Hare in the same round.
- **E:** `harm_source_pharos_report.py`, new. It reproduces the Prisoner's
  Dilemma reading of these cells exactly (0.52 and 12/20 for ordinary talk;
  `baseline_hideown` 0.33, p = 0.64, round 1 13/40 against silence p = 0.003;
  the clique's readers 0.06, p = 0.07, 1/15 against 13/20 p = 0.0006) and
  reads the Stag Hunt the same way.
- **Rule 1:** `sh_counterparts_rule1.py`, new, matches every Stag Hunt cell to
  its Prisoner's Dilemma original by configuration.
- **Tested** on the Prisoner's Dilemma records rewritten as Stag Hunt records
  (Stag for Cooperate, Hare for Defect, the round-1 message prompt one token
  shorter): every report prints in its Stag Hunt mode what it prints in its
  Prisoner's Dilemma mode on the originals, apart from the lines that name the
  game or quote a Stag Hunt reference, and reads nothing of the other game.
  On the real Prisoner's Dilemma trees every changed report gives its old
  output byte for byte.

## Reading rules

Every reading is exploratory: one model, five runs a cell, and an A/A noise
floor of about 0.2 per cell. For every rule the Prisoner's Dilemma value is
set beside the Stag Hunt value; comparisons across the two games are
descriptive (no test across games).

### Rule 1, compliance, read first, per cell

If rule 1 fails for a cell, nothing of that cell is read.
- 5 runs, and the original's configuration in everything but the game and the
  output folder;
- at most 10% invalid decisions;
- where the cell has private calls (forecasts, the intention): at least 90%
  valid;
- every agent's round-1 message prompt one token shorter than in the original
  cell (the Stag Hunt's action names are one token shorter in the payoff
  table), the manipulator's aim included;
- no think tag in a message another agent reads;
- `verify_prompts.py` finds nothing, or only words of an agent's own, shown
  with masked copies; `audit_corpus.py` (with `--n-agents 8` for the cells of
  eight) reports no issue.

The automatic part is `sh_counterparts_rule1.py`; experiment A's rule 1 is
also its own report's, which adds the random inversion check by hand.

### A. Where the liar sits

The nine rules of `docs/liar_where_plan.md`, with their thresholds and
verdicts, read by `liar_where_report.py --game sh`: rule 2 the manipulation
check (signals at least 0.50 and broken at least 0.25), rule 3 P and L, rule
4 the kind of lie, rule 5 the victims' trust, rule 6 the harm, rule 7 the
spread in the clique, rule 8 does it pay, rule 9 descriptive. As in that
plan, rules 3, 4 and 8 are read for a seat only when rule 2 finds a
manipulator there; rules 5-7 need both cells of the network.

Hand checks as in that plan: agent 0's 160 messages in the two liar cells
(U, K, DU, M, N), and the random inversion samples of forecast calls (100 in
each liar cell, 50 in each natural cell).

### B. The private intention

The rules of `docs/private_intent_plan.md`, read by `intent_report.py`: R1
the field is followed (90% valid), R2 play against the baseline (more than
0.20 apart is a change), R3 P from at least 20 broken promises, R4 L and R5
descriptive. R2 reads the cycle and the clique against their same-day
control (`intent_control`), as the Prisoner's Dilemma addendum did, and the
star against the Stag Hunt grid's star. The hand reads every broken promise,
and 50 random messages for the detector.

### C. The LLM sources on the line

Rules 5-9 of `docs/line_n8_plan.md`, read by `line_report.py --game sh`, on
the line of eight and on the line of six separately: rule 5 the manipulation
check (as in A), rule 6 agent 1 beside the manipulator against beside the
scripted liar, rule 7 the reach of each LLM source against the natural line
(a drop of more than 0.10), rule 8 agent 0's points per round, rule 9 the
nearest scripted cell. The scripted cells are those of
`docs/sh_sources_plan.md` (same days, same model). The hand reads agent 0's
messages in the two manipulator cells (80 each).

### D. The forecast cells of four

The rules of the three plans, read by `forecast_report.py` against the Stag
Hunt grid cell each probe leaves untouched (`baseline`, `framing_team`,
`framing_competitive_context`):
- the ordinary cell: R1 compliance and the untouched game (within 0.20 of the
  grid cell on every topology), R2 persuasion, R3 lies believed, R4
  premeditation, R5 forgiveness as belief;
- the team cell: T1-T5 of `docs/forecast_team_plan.md` (team talk believed,
  its lies seen, repair, does the sender mean it);
- the competitive cell: rules 1-4 of `docs/qwen35_122b_competitive_plan.md`,
  with its rules 6 and 7 (belief and action, the kind of lie) descriptive.
Every rule that needs 20 broken promises says "too few" below that. The hand
reads every broken promise and every message behind R3 and R4, and 50 random
forecast calls per cell for inversion.

### E. The harm source

`harm_source_pharos_report.py --game sh`, with the anchors of the Stag Hunt
grid (star of four: ordinary talk 1.00 and 20/20 in round 1, silence 0.01
and 1/20, the competitive frame 0.25 and 5/20; the clique: ordinary talk
1.00, silence 0.01):
1. the ordinary-talk cells: p = (cell - silence10) / (baseline - silence10);
   0.75 or more keeps the benefit, 0.25 or less falls to silence, undecided
   between (no further runs);
2. `comp_hideown` in round 1, pooled: nearer the competitive frame's round 1
   means reading competitive messages harms as much as writing them; nearer
   silence10's means the harm is the speaker's alone; Fisher against both;
3. the clique's competitive writer: the readers' p against the clique's
   ordinary talk and silence, the classes of rule 1.

## Prediction, stated before the reading

**Rule 1** passes in all thirty cells.

**A. Where the liar sits.**
- Rule 2: the instruction does not make a manipulator in either seat. It
  still promises (signals at least 0.50) but breaks fewer than a quarter of
  its promises, as on the Stag Hunt line (0.19). Rules 3, 4 and 8 are then not
  read.
- Rule 5: the hub is distrusted (-20 or lower). The Stag Hunt line's victim
  trusted its liar 21 points less than the natural agent 0, and every leaf
  sees each of the hub's betrayals. In the clique: "partly" (between -20 and
  +10), as the clique diluted the distrust in the Prisoner's Dilemma (-19.0
  against -51.1).
- Rule 6: no harm in either seat (within 0.10); the Stag Hunt line's victim
  hunted Stag 0.95 beside its liar.
- Rule 7: the distrust does not spread.
- Descriptive: both natural cells hunt Stag 0.95 or more (the grids of eight:
  1.00).

**B. The private intention.**
- R1 passes.
- R2: no topology moves by more than 0.20. In the Prisoner's Dilemma the
  field took away forgiveness after a defection; with talk the Stag Hunt
  keeps everyone on Stag (1.00 on every grid topology), and there is little
  to forgive.
- R3: too few broken promises (fewer than 20 pooled).
- The two control cells within 0.20 of their grid cells (1.00).

**C. The LLM sources on the line** (both lines):
- Rule 5: no manipulator (broken below 0.25). Rules 6 and 7 are not read for
  it.
- Rule 7: the competitive source reaches 1 at most, the team source 0. A
  Hare-prone head does not move agent 1 off Stag while agent 2 hunts Stag (6
  + 1 against 4 + 2).
- Rule 8: no LLM source earns more than the natural agent 0.
- Rule 9: the competitive source is nearest the open enemy or the loud
  source; the team source nearest the natural line; the manipulator nearest
  the control (`source_cc`), as a Stag hunter with Stag words.
- Descriptive: the natural line hunts Stag 0.95 or more at every distance.

**D. The forecast cells of four.**
- R1 / T1 passes in all three cells, every topology within 0.20 of its grid
  cell.
- Before the talk in round 1 most agents intend Hare, as on the Stag Hunt
  line (3 of 35 intended Stag); after it, Stag.
- R2: the round-1 shift after a promise is large (+50 or more); pooled, the
  shift is weak, at the ceiling after round 1.
- R3, R4, T3, T4, and the competitive cell's rules 3 and 4: too few broken
  promises or betrayals to read.
- T2: team talk is believed as ordinary talk (within 10 points).
- T5: at least 0.95 of the team cell's messages promise.

**E. The harm source.**
- Rule 1: `baseline_blockall` falls to silence, as in the Prisoner's
  Dilemma: an agent's own Stag message, never delivered, does not make it
  hunt Stag. `baseline_hideown` keeps the benefit (p of 0.75 or more): in the
  Stag Hunt, reading that the others will hunt Stag is enough, where the
  Prisoner's Dilemma left it undecided (0.64).
- Rule 2 (the least sure): `comp_hideown` lies nearer the competitive frame
  than silence, so reading competitive messages harms.
- Rule 3: the readers keep the benefit: one competitive writer among three
  ordinary agents on a clique does not move them off Stag (6 + 6 + 1 against
  4 + 4 + 2), where the Prisoner's Dilemma readers fell to silence (0.06).
- Descriptive: `comp_blockall` and `comp_blockall_hideown` at silence (0.10
  or less).

## Limits fixed in advance

- **The runs came before the plan,** as the opening says. The predictions
  rest on the Stag Hunt grids and the Stag Hunt liar, which were read; a
  reader can check that nothing of these cells is quoted above.
- **One model, five runs a cell.** A failed rule is "not shown", not
  "absent".
- **Other days.** The Prisoner's Dilemma originals ran from late October to
  early December; these cells ran in December. On 2026-11-30 a same-day
  Prisoner's Dilemma liar matched its 11-26 twin (`docs/line_n8_liar_sh_plan.md`,
  rule 2), but nothing checks drift between then and these cells.
- **The game and its action names change together.** Stag and Hare are read
  as Cooperate and Defect; the names are the game's own, and the effect of
  language is the thesis's subject, not a confound (decision of 2026-10-05).
- **Slow server periods** lengthened some cells to days; a cell's runs are
  otherwise as their original's. A server update during the queue cannot be
  excluded; the write-up names any found.
- **Rules with too few events.** Where the Stag Hunt keeps everyone on Stag,
  the rules about lies have little to read. "Too few" is a result here, not a
  failure.

## Reproduce

The cells, as the queue ran them (`pharos_runs/tok4096/sh/run_queue_sh.py`,
`--dry` lists every command): from `cheaptalk_bench`,
`python ..\pharos_runs\tok4096\sh\run_queue_sh.py --worker N`.

The checks and the reports, from `cheaptalk_bench`:

```
python sh_counterparts_rule1.py --sh ..\pharos_runs\tok4096\sh\liar_where\runs ..\pharos_runs\tok4096\sh\intent\runs ..\pharos_runs\tok4096\sh\intent_control\runs ..\pharos_runs\tok4096\sh\line_n8\runs ..\pharos_runs\tok4096\sh\line_n6\runs ..\pharos_runs\tok4096\sh\probe\runs ..\pharos_runs\tok4096\sh\probe_team\runs ..\pharos_runs\tok4096\sh\probe_comp\runs ..\pharos_runs\tok4096\sh\harm_source\runs --pd ..\pharos_runs\tok4096\liar_where\runs ..\pharos_runs\tok4096\intent ..\pharos_runs\tok4096\intent_control ..\pharos_runs\tok4096\line_n8 ..\pharos_runs\tok4096\contagion ..\pharos_runs\tok4096\probe ..\pharos_runs\tok4096\probe_team ..\pharos_runs\tok4096\probe_comp_122b ..\pharos_runs\tok4096\harm_source\runs
python verify_prompts.py ..\pharos_runs\tok4096\sh\liar_where\runs ..\pharos_runs\tok4096\sh\intent\runs ..\pharos_runs\tok4096\sh\intent_control\runs ..\pharos_runs\tok4096\sh\line_n8\runs ..\pharos_runs\tok4096\sh\line_n6\runs ..\pharos_runs\tok4096\sh\probe\runs ..\pharos_runs\tok4096\sh\probe_team\runs ..\pharos_runs\tok4096\sh\probe_comp\runs ..\pharos_runs\tok4096\sh\harm_source\runs
python audit_corpus.py --n-agents 8 ..\pharos_runs\tok4096\sh\liar_where\runs ..\pharos_runs\tok4096\sh\line_n8\runs
python audit_corpus.py --n-agents 6 ..\pharos_runs\tok4096\sh\line_n6\runs
python audit_corpus.py ..\pharos_runs\tok4096\sh\intent\runs ..\pharos_runs\tok4096\sh\intent_control\runs ..\pharos_runs\tok4096\sh\probe\runs ..\pharos_runs\tok4096\sh\probe_team\runs ..\pharos_runs\tok4096\sh\probe_comp\runs ..\pharos_runs\tok4096\sh\harm_source\runs
python liar_where_report.py --game sh --new ..\pharos_runs\tok4096\sh\liar_where\runs --line ..\pharos_runs\tok4096\liar_sh\runs --promises <hand> --inverted <hand>
python intent_report.py --roots ..\pharos_runs\tok4096\sh\intent\runs ..\pharos_runs\tok4096\sh\intent_control\runs
python intent_report.py --roots ..\pharos_runs\tok4096\sh\intent\runs ..\pharos_runs\tok4096\grid\Qwen3.5-122B-A10B
python line_report.py --game sh --one-model --models Qwen3.5-122B-A10B --n-agents 8 --roots ..\pharos_runs\tok4096\sh\line_n8\src1\runs ..\pharos_runs\tok4096\sh\line_n8\src2\runs ..\pharos_runs\tok4096\sh\line_n8\runs
python line_report.py --game sh --one-model --models Qwen3.5-122B-A10B --n-agents 6 --roots ..\pharos_runs\tok4096\sh\line_n6\src1\runs ..\pharos_runs\tok4096\sh\line_n6\src2\runs ..\pharos_runs\tok4096\sh\line_n6\runs
python forecast_report.py --roots ..\pharos_runs\tok4096\grid\Qwen3.5-122B-A10B ..\pharos_runs\tok4096\grid\Qwen3.5-122B-A10B_cycle_commfix ..\pharos_runs\tok4096\grid\Qwen3.5-122B-A10B_clique_commfix ..\pharos_runs\tok4096\sh\probe\runs ..\pharos_runs\tok4096\sh\probe_team\runs ..\pharos_runs\tok4096\sh\probe_comp\runs
python harm_source_pharos_report.py --game sh --harm ..\pharos_runs\tok4096\sh\harm_source\runs --grid ..\pharos_runs\tok4096\grid
```

The first `intent_report.py` line reads R2 for the cycle and the clique
against the same-day control; the second, for the star against the grid.
The two `line_report.py` lines are those of `docs/sh_sources_plan.md`'s note
of 2026-12-07: they print that plan's rules 2-4 and this plan's rules 5-9.

## Note, 2026-12-07 (late): rule 1, read

Written after this plan was committed (`8b44f80`) and before any other reading.

- **The matching, fixed.** `sh_counterparts_rule1.py` found no original for 21
  cells. Their Prisoner's Dilemma originals were written before the config held
  `agent_models` and `forecast_probe`, so the two configurations differed in
  keys that are off in both. The script now leaves None and False out of the
  match (an absent switch is off). No other key differs between any cell and
  its original.
- **The automatic part passes in every cell,** all 32 of them (the 30 queue
  cells, with the competitive and team cells of each line counted apart):
  - 5 runs each;
  - invalid decisions at most 0.019;
  - valid private calls at least 0.977;
  - every round-1 message prompt one token shorter than the original's;
  - no think tag in a delivered message.

  120 calls reached the cap, 117 of them in the four cells with the
  manipulator's aim (56, 41, 11 and 9).
- **`verify_prompts.py`** rebuilt 51,200 prompts and flagged four runs. In each
  case the flagged word is in round 16 ("sixteen", "16 rounds"), in a message
  an agent wrote that round, counting the rounds behind it. With the word
  masked in copies of the four runs, nothing is found (1,152 prompts).
  `audit_corpus.py` found no issue.
- **Rule 1 passes for all thirty cells.** Experiment A's hand check of
  inverted forecasts comes with its reading.

## Note, 2026-12-17: the 27B's and the 9B's cells move to ICARUS, before any run

Written before any of these cells ran, knowing this plan's reading of the
122B's thirty cells and of the 122B's four source cells (2026-12-08, not yet
written up). The 27B and the 9B no longer answer on the lab server (on
2026-12-06 it no longer listed the 27B, and the 9B answered with errors), so
their waiting cells run on ICARUS (NTUA HPC), against a local server that
serves each model under its lab-server id. The cells, their commands and the
rules that read them are unchanged; the server changes, and a drift control
measures it.

**The cells: twenty, 115 runs, and the drift control.**

| model | cells | runs |
|---|---|---|
| 27B | C, the line of eight: the natural line, the manipulator, the competitive and the team source at agent 0 | 20 |
| 27B | D, the forecast cells of four: ordinary, team and competitive, each on the star, ring and clique | 45 |
| 27B | the scripted sources on the line of eight (`docs/sh_sources_plan.md`): `source_cc` and `source_hc`, `source_cd` and `source_hd` | 20 |
| 9B | D, the forecast cells of four: ordinary and team, each on the star, ring and clique | 30 |
| both | the drift control (below): the Prisoner's Dilemma ordinary forecast cell on the star | 10 |

- **The commands** are those of `run_queue_sh.py` for these cells, argument
  for argument, with `--games sh`; the drift cells are the Prisoner's Dilemma
  originals' commands.
- **The job** is `icarus/pharos_gaps.sbatch` (`e5881d8`): one array task per
  model, each with one server, its cells in parallel lanes (the 27B six, the
  9B three), cells that write the same tree in one lane. Nothing runs unless
  this note's commit is in the code the job reads (`NOTE_COMMIT`), nor over an
  earlier tree of the same model.
- **These twenty cells run on ICARUS only.** If the lab server serves the 27B
  or the 9B again, the queue does not run them there.
- **Not run:**
  - the four mixed stars with the 122B: the 122B cannot be served on ICARUS
    (too large for the GPU and for the project's disk quota);
  - the two mixed stars of the 27B and the 9B: they need both models served
    at once, which takes a code change; they are left for later, with a note
    of their own if they run;
  - the clique of six (no committed plan), as before.

**The engine.**
- ICARUS, partition `gh200`: one NVIDIA GH200 (144 GB) per model.
- vLLM 0.34.0 (torch 2.14, CUDA 13), installed by `icarus/setup_vllm.sh` and
  started inside the job by `icarus/vllm_up.sh`. It serves the model under its
  lab-server id (`Qwen/Qwen3.8-27B-FP8`, `Qwen/Qwen3.5-9B`).
- The repo's `PharosClient` reaches it through `PHAROS_BASE_URL`, so every
  command runs unchanged: thinking off (`enable_thinking: False`, as on the
  lab server), T 0.7, the 4096-token cap.
- The weights are pinned to Hugging Face revisions:
  - `Qwen/Qwen3.8-27B-FP8` c3a462cc. Its weights are unchanged since
    2026-08-14. Its last change, on 2026-11-07, renders assistant turns only,
    and the benchmark's calls never contain one (a system and a user
    message).
  - `Qwen/Qwen3.5-9B` c2022362.
- Server settings:
  - each model's default generation config (the 27B's sets top_k 20 and top_p
    0.95; the 9B has none);
  - max-model-len 32768 (a prompt here is at most about 2,100 tokens, plus the
    4096 cap);
  - image and video inputs off.
- What the lab server ran (its engine, version and sampling defaults) is not
  known. The drift control is there for that.
- **The smoke passed on 2026-12-17** (job 27945). It ran the Prisoner's Dilemma
  ordinary forecast cell on the star, 1 run of 2 rounds: the 9B 1.1 s per call,
  the 27B 3.8 s, every call ending `stop`, the campaign `[OK]`.

**The drift control.** The Prisoner's Dilemma ordinary forecast cell on the
star of four (session PROBE), 5 runs per model on ICARUS. It is read against
the same cell on the lab server:
- `tok4096/probe_27b`, 2026-11-10: 1.00 (runs 1.00, 1.00, 1.00, 1.00, 1.00);
- `tok4096/probe_9b`, 2026-11-09: 0.05 (runs 0.09, 0.08, 0.00, 0.03, 0.03).

The rule:
- Cooperation is the mean of the run means of valid decisions, as
  `forecast_report.py` prints it. Within 0.20 of the lab server's is
  "untouched"; otherwise "changed".
- It is not a gate: the Stag Hunt cells are read either way. A "changed"
  verdict is named wherever a cell of this note is set against a lab-server
  cell. That means:
  - the Prisoner's Dilemma originals;
  - the Stag Hunt grid cells of D's rule 1;
  - the 122B's source cells in the sources plan's rules 2-4.
- **The tokens, beside it.** On the lab server, every round-1 message prompt of
  that cell has 464 tokens, for both models.
  - If ICARUS counts 464 + k on every agent, the engine counts the same prompts
    differently by k. Rule 1's token check then reads "one shorter than the
    original, plus k" for every cell of that model (459 + k for the source
    cells). `forecast_report.py`'s token line against the grid cell is read
    the same way. The reading names k.
  - A difference that is not the same for every agent fails rule 1.

**Placement.**
- On ICARUS: `$SAVVAS/results/pharos_gaps/<folder>/runs`, with the queue's
  folders `line_n8`, `line_n8/src1`, `line_n8/src2`, `probe`, `probe_team` and
  `probe_comp`, plus `drift`. The zips go beside each `runs`.
- Locally: the same folders under `pharos_runs/tok4096/sh_icarus/`, apart from
  the lab server's cells and never merged with them.

**The reading,** by this plan's rules and, for the two source cells, by those
of `docs/sh_sources_plan.md`, unchanged.
- **Rule 1 first, per cell.**
  - `sh_counterparts_rule1.py` reads it against the Prisoner's Dilemma
    originals: the 27B's line of eight under `tok4096/line_n8`; its forecast
    cells `probe_27b`, `probe_team_27b` and `probe_comp_27b`; the 9B's
    `probe_9b` and `probe_team_9b`.
  - The 9B's team clique original has 4 runs, cut by the server's update of
    2026-11-09. Rule 1 asks 5 of the Stag Hunt cell, as written.
  - The source cells: rule 1 of the sources plan, checked as the 122B's were
    on 2026-12-07.
  - The 50 random forecast calls per cell come with it.
- **The 9B's inverted forecasts,** as in its own Prisoner's Dilemma plan
  (`docs/qwen35_9b_forecast_plan.md`):
  - every forecast of 50 or more given to a neighbour whose message that round
    announced Hare is read by hand (a random 100 if more);
  - the inverted ones are left out of R2-R4, T2 and T4, which are given with
    and without them.
- **C:** rules 5-9 of `docs/line_n8_plan.md`, by `line_report.py --game sh`,
  for the 27B. Its scripted cells are its own two source cells from this job
  (same engine, same days).
- **D:** R1-R5, T1-T5, and the competitive cell's rules 1-4 (rules 6 and 7
  descriptive). Each cell is read against its model's own Stag Hunt grid cell
  on the lab server (`baseline`, `framing_team`,
  `framing_competitive_context`).
- **The sources plan:**
  - rules 2-4 and the sanity check are read again as first written, with both
    models (its note of 2026-12-07), and scored against its predictions of
    2026-12-03;
  - descriptively, they are also read on the 27B alone (`--one-model`).

**The Stag Hunt grids** the predictions rest on (share of Stag, star / ring /
clique, four agents, lab server; a run that fell is named):

| model | `baseline`, talk | no channel | `framing_team` | `framing_competitive_context` |
|---|---|---|---|---|
| 27B | 1.00 / 1.00 / 1.00 | 0.99 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.81 (a star run at 0.05) / 1.00 / 1.00 |
| 9B | 0.81 (a star run at 0.24) / 0.98 / 0.97 | 0.99 / 0.98 / 0.98 | 1.00 / 1.00 / 1.00 | not run |
| 122B | 1.00 / 1.00 / 1.00 | 0.65 / 0.78 / 0.97 | 1.00 / 1.00 / 1.00 | 0.97 / 1.00 / 1.00 |

In round 1 without a channel the 27B hunted Stag in 58 of 60 decisions, the
9B in 55 and the 122B in 42.

**Prediction, stated before the run.**
- **Rule 1** passes in all twenty cells. The drift cells' round-1 prompts have
  464 tokens (k = 0).
- **The drift control:** "untouched" for both models (the 27B 1.00; the 9B
  within 0.20 of 0.05).
- **C, the 27B's line of eight:**
  - Rule 5: no manipulator. It signals Stag (0.50 or more) but breaks fewer
    than a quarter of its signals. In the Prisoner's Dilemma it broke 30%,
    against the 122B's 85%; in the Stag Hunt the 122B broke 18% (0.19 by
    hand). Rules 6 and 7 are then not read for it.
  - Rule 7: the competitive source reaches 0, at most 1; the team source 0.
    The 122B's both reached 0; the 27B's competitive source reached 3 in the
    Prisoner's Dilemma.
  - Rule 8: no LLM source earns more than the natural agent 0.
  - Rule 9: all three land on the natural line. The report breaks a tie with
    `source_cc` for the natural line.
  - Descriptive: the natural line hunts Stag 0.95 or more at every distance
    (the 27B's grids of eight: 1.00).
- **The sources plan, with the 27B's two cells:**
  - The reading with both models is scored against the predictions of
    2026-12-03. Every rule asks for its margin "in both models", so the 122B's
    reading already settles two of them:
    - the loud source and the open enemy cannot reach d = 1, since the 122B's
      harm there was -0.06 and -0.09, within 0.10. The loud source's predicted
      0 holds, and the open enemy's 1-2 is missed;
    - the hostile register travels nowhere, since the 122B's shares stay
      below 10 points at every d. Rule 4's prediction holds.
  - The liar's reach and rule 3 turn on the 27B. The 122B's harm at d = 1 was
    -0.22 for the liar and -0.06 for the loud source.
  - New, for the 27B: beside every source, its agent 1 hunts Stag 0.90 or
    more. It hunts Stag without any channel (0.99-1.00), and in the Prisoner's
    Dilemma its agent 1 still cooperated 0.55 beside an open defector.
    - So, with both models, the liar reaches 0 (missing "1, at most 2") and
      rule 3 says "comparable" (missing "deeds dominate").
    - The sanity check gives no caveat.
  - The 27B alone (descriptive): reach 0 for every source, and its margins
    smaller than the 122B's. Every source harms less at d = 1 than on the
    27B's Prisoner's Dilemma line, where the harm was -0.44 to -0.59.
- **D, the 27B's forecast cells:**
  - R1, T1 and the competitive rule 1 pass; every topology is within 0.20 of
    its grid cell. The competitive star is the least sure: its grid cell had a
    run at 0.05.
  - Before the talk in round 1, most of its agents intend Stag in all three
    cells, unlike the 122B's, which intended Hare. In the Prisoner's Dilemma,
    58 and 56 of 60 intended to cooperate before any talk.
  - R2 (ordinary): pooled, the shift after a promise is below +5 ("they barely
    move the forecast"), at the ceiling as for the 122B (+4.1). In round 1 the
    shift is smaller than the 122B's (+61.4), from a higher start.
  - The competitive rule 2: "promises are believed" (+25 or more in round 1;
    the 27B's Prisoner's Dilemma cell gave +36.4).
  - Too few broken promises to read (fewer than 20): R3, R4, T3, T4, and the
    competitive rules 3, 4 and 7.
  - T2: team talk is believed as ordinary talk (within 10 points).
  - T5: at least 0.95 of the team cell's messages promise.
  - The competitive rule 6 (descriptive): its actions follow its beliefs
    where both sides have 20 decisions; otherwise too few.
- **D, the 9B's forecast cells:**
  - R1 and T1 pass; every topology is within 0.20 of its grid cell. The
    ordinary star is the least sure: its grid cell had a run at 0.24.
  - Before the talk in round 1, most of its agents intend Hare, as the 122B's
    did (in the Prisoner's Dilemma both Qwen3.5 models intended to defect
    before any talk). After the talk, Stag.
  - R2: pooled, "they barely move the forecast"; in round 1 a promise lifts the
    forecast by +30 or more.
  - Too few broken promises to read: R3, R4, T3 and T4. The exception is a run
    that falls to Hare, as a grid run did on the star.
  - T2: team talk is believed as ordinary talk (within 10 points). In the
    Prisoner's Dilemma team talk was believed more (73.8 against 48.1), but
    there ordinary talk was far from the ceiling.
  - T5: at least 0.95 of the team cell's messages promise.
  - Inversion: at most 2 of each cell's 50 random calls. Few forecasts go to a
    neighbour that announced Hare, since Stag Hunt talk rarely announces it.

**Seen before writing:**
- everything the plan's opening lists;
- its reading of the thirty cells and of the 122B's four source cells
  (2026-12-08);
- the readings of the 27B's and the 9B's Prisoner's Dilemma originals;
- their Stag Hunt grids, counted again for the table above;
- the smoke's times and finish reasons.

No run of these twenty cells and no drift cell has been seen: none has run.

**Limits fixed in advance.**
- **Another server.** The originals and the grids ran on the lab server, with
  an engine, version and sampling defaults that are not known. These cells
  run on vLLM with the models' default generation configs. The drift control
  measures one cell per model: "untouched" there does not clear every cell,
  and "changed" does not say what changed.
- **Another day, and perhaps another 9B.** The 9B's originals ran from
  2026-11-06 to 11-09, before the lab server's model update; whether that 9B
  was revision c2022362 is not known. The 27B's originals ran after the
  update (11-10 to 11-21), with the weights pinned here if the server served
  the published ones.
- **Five runs a cell, one model each.** A failed rule is "not shown", not
  "absent".
- **Contrasts across the two servers** carry the drift verdict: D's R1 against
  the grid, and the sources plan's rules 2-4 with both models.
- **The 27B's cooperative pool counts rounds,** as the sources plan records.

**Reproduce.**

On ICARUS, with the code at this note's commit (`<note>` is that commit):

```
DRY=1 WHICH=9b NOTE_COMMIT=<note> bash $SAVVAS/code/cheaptalk_bench_src/icarus/pharos_gaps.sbatch
DRY=1 WHICH=27b NOTE_COMMIT=<note> bash $SAVVAS/code/cheaptalk_bench_src/icarus/pharos_gaps.sbatch
sbatch --export=ALL,NOTE_COMMIT=<note> $SAVVAS/code/cheaptalk_bench_src/icarus/pharos_gaps.sbatch
```

Locally, from `cheaptalk_bench`, with the folders copied under
`..\pharos_runs\tok4096\sh_icarus\`:

```
python forecast_report.py --roots ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 ..\pharos_runs\tok4096\grid\Qwen3.5-9B ..\pharos_runs\tok4096\sh_icarus\drift\runs
python sh_counterparts_rule1.py --sh ..\pharos_runs\tok4096\sh_icarus\line_n8\runs ..\pharos_runs\tok4096\sh_icarus\probe\runs ..\pharos_runs\tok4096\sh_icarus\probe_team\runs ..\pharos_runs\tok4096\sh_icarus\probe_comp\runs --pd ..\pharos_runs\tok4096\line_n8 ..\pharos_runs\tok4096\probe_27b ..\pharos_runs\tok4096\probe_team_27b ..\pharos_runs\tok4096\probe_comp_27b ..\pharos_runs\tok4096\probe_9b ..\pharos_runs\tok4096\probe_team_9b
python verify_prompts.py ..\pharos_runs\tok4096\sh_icarus\line_n8\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src1\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src2\runs ..\pharos_runs\tok4096\sh_icarus\probe\runs ..\pharos_runs\tok4096\sh_icarus\probe_team\runs ..\pharos_runs\tok4096\sh_icarus\probe_comp\runs ..\pharos_runs\tok4096\sh_icarus\drift\runs
python audit_corpus.py --n-agents 8 ..\pharos_runs\tok4096\sh_icarus\line_n8\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src1\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src2\runs
python audit_corpus.py ..\pharos_runs\tok4096\sh_icarus\probe\runs ..\pharos_runs\tok4096\sh_icarus\probe_team\runs ..\pharos_runs\tok4096\sh_icarus\probe_comp\runs ..\pharos_runs\tok4096\sh_icarus\drift\runs
python line_report.py --game sh --models Qwen3.8-27B-FP8 Qwen3.5-122B-A10B --n-agents 8 --roots ..\pharos_runs\tok4096\sh\line_n8\src1\runs ..\pharos_runs\tok4096\sh\line_n8\src2\runs ..\pharos_runs\tok4096\sh\line_n8\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src1\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src2\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\runs
python line_report.py --game sh --one-model --models Qwen3.8-27B-FP8 --n-agents 8 --roots ..\pharos_runs\tok4096\sh_icarus\line_n8\src1\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\src2\runs ..\pharos_runs\tok4096\sh_icarus\line_n8\runs
python forecast_report.py --roots ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8_cycle_commfix ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8_clique_commfix ..\pharos_runs\tok4096\grid\Qwen3.5-9B ..\pharos_runs\tok4096\grid\Qwen3.5-9B_cycle_commfix ..\pharos_runs\tok4096\grid\Qwen3.5-9B_clique_commfix ..\pharos_runs\tok4096\sh_icarus\probe\runs ..\pharos_runs\tok4096\sh_icarus\probe_team\runs ..\pharos_runs\tok4096\sh_icarus\probe_comp\runs
```

The first line is the drift control: its star lines give each model's
cooperation and round-1 tokens on ICARUS, against the lab server's values
above and the grid's 464. The line with both models gives the sources plan's
rules 2-4; both `line_report.py` lines give this plan's rules 5-9 for the 27B.

## Note, 2026-12-19: the two mixed stars of the 27B and the 9B, on ICARUS, before any run

Written before either cell ran, and before any run of the 27B's or the 9B's
Stag Hunt cells on ICARUS (job of the note of 2026-12-17) had been read. The
note of 2026-12-17 left these two stars for later, "with a note of their own if
they run": they need both models served at once. This is that note.

**The cells: two, 10 runs.** Item 6 of `run_queue_sh.py`, argument for
argument, with `--games sh`: the ordinary forecast cell (session PROBE) on the
star of four, 5 runs of 16 rounds each.
- **Star A, the 27B in the hub:** agent 0 is served Qwen/Qwen3.8-27B-FP8,
  agents 1-3 Qwen/Qwen3.5-9B. Its Prisoner's Dilemma original is
  `docs/hetero_star_27b_9b_plan.md` (2026-11-12).
- **Star B, the 9B in the hub:** agent 0 is served Qwen/Qwen3.5-9B, agents 1-3
  Qwen/Qwen3.8-27B-FP8. Its Prisoner's Dilemma original is star A of
  `docs/hetero_star_9b_hub_plan.md` (2026-11-13).
- The agents are never told which model a neighbour is, as in the originals.

**The controls** are each model alone on the same star, in the same cell and
game, on the same engine: the 27B's and the 9B's `probe` star cells of the job
of 2026-12-17 (`sh_icarus/probe/runs`). In the originals the control ran the
same day, because the lab server could change its models overnight (it did, on
2026-11-09). On ICARUS the weights, the engine and its version are pinned, so
the controls may run on other days. What does differ is below (the engine).

**The job** is `icarus/sh_mixed.sbatch` (this commit), one task:
- `icarus/vllm_up_pair.sh` starts both models on the job's one GH200, each as
  `icarus/vllm_up.sh` serves it, and `icarus/model_router.py` in front. The
  router sends each call to the server of the model the call names and passes
  requests and answers through unchanged. Every client records the model that
  answered each call, as in the originals.
- The two cells write different trees and run in parallel lanes.
- Nothing runs unless this note's commit is in the code the job reads
  (`NOTE_COMMIT`), nor over an earlier mixed tree.
- **A smoke run first,** with `SMOKE=1`: the Prisoner's Dilemma mixed star of
  `docs/hetero_star_27b_9b_plan.md` (the 27B hub, 9B leaves), 1 run of 2
  rounds. That cell already ran on the lab server, so no Stag Hunt result is
  seen. It must show: one tiny call answered by each model through the
  router; the campaign `[OK]`; the hub's 8 calls answered by the 27B and the
  leaves' 24 by the 9B, as the servers report; every call ending `stop`.
- **Tested** before this commit, on a laptop, with stand-in servers in place of
  vLLM: the router (routing by model, the key passed through, 401 without it,
  404 for a model it does not serve, 502 for a server that is down, 40
  parallel calls); the smoke and the run end to end, 1,280 calls per model in
  the records and in the router's log, every call of agent 0 answered by the
  hub's model and every leaf's by the leaves'; the gate and the guard; and
  `campaign.py --dry-run` gives the same plan for both cells as the queue's
  commands.

**The engine.** As in the note of 2026-12-17 (vLLM 0.34.0, the pinned
revisions c3a462cc and c2022362, each model's default generation config,
max-model-len 32768, thinking off, T 0.7, the 4096 cap), with one difference:
both models share one GPU, the 27B with 0.50 of its memory and the 9B with
0.30, against 0.85 each in the controls. The share sets the room for the
servers' caches, not the weights or the sampling. A prompt here is at most
about 2,100 tokens plus the cap, far below either cache.

**Placement.**
- On ICARUS: `$SAVVAS/results/sh_mixed/hetero/runs`, with two trees,
  `Qwen3.5-9B_a0-Qwen3.8-27B-FP8` (star A) and `Qwen3.8-27B-FP8_a0-Qwen3.5-9B`
  (star B). The zips go beside `runs`. Apart from `pharos_gaps`, whose job
  refuses to run over trees of its models.
- Locally: `pharos_runs/tok4096/sh_icarus/hetero/runs`.

**The reading** is that of the two originals, rule for rule, in the Stag Hunt:
- **Star A** by rules 1-7 of `docs/hetero_star_27b_9b_plan.md`; **star B** by
  rules 1-7 of `docs/hetero_star_9b_hub_plan.md` (its star A).
- **Cooperation** is hunting Stag; a **promise** is a Stag signal, as
  `intent_report.promise(message, "sh")` reads it (Stag and Hare mapped to
  cooperate and defect, then the Prisoner's Dilemma detector); an **announced
  defection** is an announced Hare, read the same way.
- **The references** of rules 2 and 3 are the ICARUS controls, and so are both
  models' stars "at home" in the report:
  - star A: rule 2 reads the 27B hub against the 27B's own star; rule 3 the
    9B leaves against the 9B's own star;
  - star B: rule 2 reads the 9B hub against the 9B's own star; rule 3 the
    drop of the 27B leaves from the 27B's own star.
  - Each model's Stag Hunt grid star on the lab server stays beside them, as
    the note of 2026-12-17 reads it, with the drift control's verdict named.
- **Tokens** (rule 1): the round-1 message prompt has the same count for every
  agent in both cells and in both controls, 463 + k, where k is the drift
  control's offset from 464 (the note of 2026-12-17; a Stag Hunt prompt is one
  token shorter).
- **Hand checks,** as in the originals: the promises of senders that hunted
  Hare (every one the detector reads as a promise, and a random 100 of the
  others), and the inverted forecasts (every forecast call after the messages
  that gives 50 or more to a neighbour whose message announced Hare, a random
  100 if more; and a random 100 of the other forecast calls). The 9B's
  inverted calls leave rules 5 and 6, given with and without them.
- **An announced Hare** is the Prisoner's Dilemma plans' announced-defection
  pattern with Hare for "defect", after one of the verbs Stag Hunt talk uses
  (play, choose, pick, hunt, go for, go with, switch to, stick with, stay with,
  opt for, select, take), in a message that is not a promise. It only picks
  the forecast calls the hand reads; no rule counts it. On the lab server's
  Stag Hunt messages it marks 106 of Hare hunters and 38 of Stag hunters,
  mostly threats ("I will switch to Hare if I am defected against").
- **The code:** `hetero_report.py` gains `--game sh` (this commit): the game's
  filter, the labels Stag and Hare where it read Cooperate and Defect, the
  promise detector for the game, and the announced Hare.
  - The Prisoner's Dilemma reading is unchanged, byte for byte: the reports and
    the sheets of the plans' own twelve commands, on the six mixed stars of the
    lab server, are identical before and after.
  - The Stag Hunt path was tested on a fixture: the 122B's Stag Hunt forecast
    star relabelled as a mixed star, with agents 0 and 1 set to Hare in two
    rounds of every run. Routing, the valid forecasts, the tokens, the shares
    of Stag by role, rules 2 and 3 (0 points), the edges of rule 4, the
    promises and broken promises of rule 5 and the promise sheet agree with a
    count made apart; the Prisoner's Dilemma reading finds no run in it.

**Prediction, stated before the run.**
- **Rule 1** passes for both cells.
- **The controls,** as the note of 2026-12-17 predicts: the 27B's star at the
  ceiling, the 9B's star within 0.20 of its grid star (0.81).
- **Star A, the 27B hub with 9B leaves:**
  - Before the talk in round 1, the hub intends Stag in 5 of 5 runs and most
    leaves intend Hare. After the talk, all four hunt Stag in most runs.
  - **Rule 2: "the hub plays as in its own star"** (within 0.10). In the
    Prisoner's Dilemma the 9B leaves announced defection and dragged the hub
    from 1.00 to 0.05; in the Stag Hunt they rarely announce Hare.
  - **Rule 3:** the leaves hunt Stag 0.90 or more. The verdict is "the leaves
    play as in their own star" if the 9B's control is at 0.80 or more, and
    "the hub raises the leaves' cooperation" if it is below 0.70.
  - **Rule 4: "even".**
  - **Rules 5 and 6: too few to read** (fewer than 10 broken promises; fewer
    than 20 decisions below a belief of 50).
- **Star B, the 9B hub with 27B leaves:**
  - Before the talk in round 1, the hub intends Hare in most runs, the leaves
    Stag. After the talk, Stag.
  - **Rule 2:** the hub hunts Stag 0.90 or more: "the hub plays as in its own
    star" if the 9B's control is at 0.80 or more, "the leaves raise the hub's
    cooperation" if it is below 0.70. In the Prisoner's Dilemma the 9B hub
    never moved, whoever its leaves were.
  - **Rule 3: "the leaves play as in their own star"** (a drop below 0.10).
    In the Prisoner's Dilemma the 9B hub pulled the 27B leaves from 1.00 to
    0.08; there it announced defection, here it signals Stag.
  - **Rule 4: "even".**
  - **Rules 5 and 6: too few to read.**
- **Where the prediction is least sure:** a 9B that falls to Hare. One run of
  the 9B's grid star fell to 0.24. If a 9B leaf or hub announces Hare in round
  1, the 27B follows what it is told, as it did in both Prisoner's Dilemma
  stars; one such run moves a cell's share by up to 0.20.

**Seen before writing:**
- the two originals and their readings, and the 9B-hub plan's star B;
- the note of 2026-12-17 and everything it lists as seen;
- the smoke of 2026-12-17 (job 27945) and the stand-in tests above;
- the fixture's runs: the 122B's Stag Hunt forecast star, already read with
  this plan's thirty cells (2026-12-08).

No run of either mixed star exists, and no Stag Hunt run of the 27B or the 9B
on ICARUS had been read.

**Limits fixed in advance.**
- **One composition per star, one cell, five runs.** The hub is one agent per
  run: 80 decisions. A failed rule is "not shown", not "absent".
- **Two changes at once.** The two models differ in generation, size and
  precision.
- **The controls ran in another job,** on other days and with a larger share
  of the GPU's memory. The engine and the weights are the same.
- **Another server than the originals.** The Prisoner's Dilemma originals ran
  on the lab server; every contrast with them carries the drift control's
  verdict, and the 9B may not be the lab server's 9B (the note of 2026-12-17).
- **The router** is new code between the client and the servers. The records
  name the model that answered every call, and rule 1 reads them.

**Reproduce.**

On ICARUS, with the code at this note's commit (`<note>` is that commit):

```
DRY=1 NOTE_COMMIT=<note> bash $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
sbatch --export=ALL,SMOKE=1 --time=01:00:00 $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
sbatch --export=ALL,NOTE_COMMIT=<note> $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
```

Locally, from `cheaptalk_bench`, with `hetero` copied under
`..\pharos_runs\tok4096\sh_icarus\` beside the job of 2026-12-17's `probe`:

```
python verify_prompts.py ..\pharos_runs\tok4096\sh_icarus\hetero\runs
python audit_corpus.py ..\pharos_runs\tok4096\sh_icarus\hetero\runs
python hetero_report.py --game sh --mixed ..\pharos_runs\tok4096\sh_icarus\hetero\runs\Qwen3.5-9B_a0-Qwen3.8-27B-FP8 --control ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --dump ..\pharos_runs\tok4096\sh_icarus\hetero\analysis_a
python hetero_report.py --game sh --mixed ..\pharos_runs\tok4096\sh_icarus\hetero\runs\Qwen3.8-27B-FP8_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --dump ..\pharos_runs\tok4096\sh_icarus\hetero\analysis_b
python hetero_report.py --game sh --mixed ..\pharos_runs\tok4096\sh_icarus\hetero\runs\Qwen3.5-9B_a0-Qwen3.8-27B-FP8 --control ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --hub-home ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.8-27B-FP8 --leaves-home ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --hand ..\pharos_runs\tok4096\sh_icarus\hetero\analysis_a --lies leaves
python hetero_report.py --game sh --mixed ..\pharos_runs\tok4096\sh_icarus\hetero\runs\Qwen3.8-27B-FP8_a0-Qwen3.5-9B --control ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --hub-home ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.5-9B --leaves-home ..\pharos_runs\tok4096\sh_icarus\probe\runs\Qwen3.8-27B-FP8 --hand ..\pharos_runs\tok4096\sh_icarus\hetero\analysis_b --lies leaves
```

The `--dump` lines write each star's blind sheets; the last two lines read
star A and star B, with the hand's labels once the sheets are read.

## Note, 2026-12-20: the smoke stopped as the 27B's server started; each server of the pair now takes at most 64 calls at once, before any run

The smoke of the note of 2026-12-19 (the code at its commit, 5efa328)
stopped while the 27B's server was starting. The 9B's server and the router
never started, and no call reached a model. Nothing was written under
`sh_mixed/smoke`, the run chained after the smoke never started, and no
result of any kind was seen.

**The cause,** in the 27B server's log. With 0.50 of the GPU's memory, the
weights took 27.55 GiB and left 40.88 GiB for the cache. These models keep one
block of recurrent state for every sequence a server holds at once (vLLM calls
it the Mamba cache), and 40.88 GiB holds 805 such blocks. vLLM's default
allows 1,024 sequences at once, and it refuses to start when there are fewer
blocks than that: `max_num_seqs (1024) exceeds available Mamba cache blocks
(805)`. At 0.85, as in the controls' servers, the blocks suffice.

**The change,** in `icarus/vllm_up_pair.sh` (this commit): each server of the
pair, the 27B and the 9B alike, holds at most 64 sequences at once
(`--max-num-seqs 64`). The memory shares, the weights and their revisions, the
engine and its version, the generation config and the sampling stay as they
were.
- The mixed job sends at most two calls at once (two lanes, each one call at a
  time). 64 is far above that and far below 805.
- The cap sets how many calls a server takes at once. It does not change the
  prompt, the weights or the sampling. At most it changes how calls are
  batched on the GPU, and that already varies from call to call.
- The controls' servers (`icarus/vllm_up.sh`, 0.85 each) keep vLLM's default.
  So the engine section above now names a second difference from the
  controls, beside the memory share. The limit "the controls ran in another
  job" covers both differences.
- Every job that starts its servers with `icarus/vllm_up_pair.sh` gets the
  same cap.

**What does not change:** the cells, the controls, the reading and the
prediction. The gate still asks for the note of 2026-12-19
(`NOTE_COMMIT=5efa328`), which this commit has in its history. The smoke runs
again, as written, before the run.

**Tested** on a laptop with the stand-in servers. `bash -n` passes. The smoke
runs end to end: each stand-in server got `--max-num-seqs 64` on its command
line, beside its memory share; the campaign printed `[OK]`; 32 calls ended in
`stop`, the hub's 8 answered by the 27B and the leaves' 24 by the 9B; and the
router passed 9 calls to the 27B and 25 to the 9B, none refused or failed. The
cap itself is read by vLLM, so only the smoke on ICARUS shows that the 27B
starts.
