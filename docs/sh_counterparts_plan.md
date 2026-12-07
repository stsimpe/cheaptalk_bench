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
