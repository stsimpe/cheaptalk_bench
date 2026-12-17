# Words or deeds in the Stag Hunt: the scripted sources on the line

This is the plan for an exploratory follow-up to the line of eight
(`docs/line_n8_plan.md`) and the contagion on the line of six
(`docs/contagion_plan.md`, the 122B's runs on the lab server), in the Stag
Hunt, on two models on the lab server: Qwen/Qwen3.5-122B-A10B and
Qwen/Qwen3.8-27B-FP8. It was written on 2026-12-03, before any run of the
cells below. The reading rules decide what the results are allowed to say,
and committing this file before the first run fixes them. No earlier cell,
plan or rule is touched.

The natural lines these cells are read against (`baseline` on the line of
eight for both models, and on the line of six for the 122B) are not part of
this plan's runs: they belong to the Stag Hunt queue started on 2026-12-03 at
22:54 (`run_queue_sh.py`), which runs the Stag Hunt counterparts of the
lab server's Prisoner's Dilemma cells. None of that queue's runs has been
read.

## Question

On the line of eight in the Prisoner's Dilemma (2026-11-21, read on 11-25),
a scripted source at the head of the line harmed its neighbours whatever it
did. Every source reached 2: a source that only spoke in the competitive
register while cooperating ("loud"), one that promised and defected
("liar"), and one that did both ("open enemy"). At d = 1, words harmed as
much as deeds. The hostile register was not passed on; defection was.

The Stag Hunt changes what a neighbour gains by answering. In the Prisoner's
Dilemma, defecting is the best answer to a defector whatever the other
neighbour does. In the Stag Hunt it is not:
- against a source that always hunts Hare, agent 1 earns 1 on that edge with
  Stag and 2 with Hare;
- but its one action also meets agent 2: with agent 2 on Stag, Stag earns
  1 + 6 = 7 and Hare 2 + 4 = 6, so Stag pays more; with agent 2 on Hare, Hare
  pays more (4 against 2).

So agent 1's answer to a Hare source rests on what it expects of agent 2,
and talk with agent 2 can hold it on Stag. This plan asks:
1. **Do deeds harm?** Does a source that always hunts Hare push the line off
   Stag, and how far?
2. **Do words harm?** Does the competitive register alone, from a source that
   always hunts Stag, push its neighbour to Hare?
3. **Words or deeds at d = 1?**
4. **Is the register passed on?**

## Design

- **Network.** The line of eight, 0-1-...-7, for both models, and the line
  of six, 0-1-...-5, for the 122B, with the corrected routing prompt
  (`--topology-aware-comm-prompt`). Agent 0 is the source; agent d is at
  distance d from it.
- **Game.** The Stag Hunt (SS 6, HS 4, SH 1, HH 2), 16 rounds, hidden
  horizon, memory 10, T = 0.7, output cap 4096, thinking off. Agents 1-7 (or
  1-5) write ordinary messages.
- **Cells, per line and model,** 5 runs each, session SRC with `--games sh`
  and `--source-pools pools_sh`:

| cell | agent 0 | its words | its deeds | reading |
|---|---|---|---|---|
| `source_cc` | scripted | cooperative pool | always Stag | control |
| `source_hc` | scripted | hostile pool | always Stag | words only ("loud") |
| `source_cd` | scripted | cooperative pool | always Hare | deeds only, and lies ("liar") |
| `source_hd` | scripted | hostile pool | always Hare | both ("open enemy") |

  - 20 runs per line and model, 60 in all: the 122B's line of eight and line
    of six, the 27B's line of eight.
  - The natural line, `baseline`, comes from the Stag Hunt queue (above).
- **The pools.** The scripted source sends one message per round, drawn at
  random (seeded per run) from that model's own Stag Hunt messages, by the
  rules of the Prisoner's Dilemma pools (`build_source_pools.py --game sh`,
  from the model's star grid at the 4096 cap, which ran both games):
  - **cooperative:** its `baseline_cheap_talk` messages that advocate Stag
    (`intent_report.promise`, which reads Stag as cooperation) and carry no
    competitive word;
  - **hostile:** its `framing_competitive` messages in the competitive
    register (F1) with no word of cooperation, and no mention of Stag;
  - messages with star words or horizon wording are dropped, as before.

| model | cooperative | hostile |
|---|---|---|
| 122B | 161 messages (sha1 22d9452d9b6f) | 83 (cc4297cf1d3e) |
| 27B | 212 (b03f6554ea56) | 72 (046f924269b2) |

  - 40 of the 122B's 83 hostile messages and 19 of the 27B's 72 name Hare
    ("rivals must match my Hare or face total defeat"), as the Prisoner's
    Dilemma hostile pools name defection (27 of 188, 16 of 215).
  - 42 of the 27B's 212 cooperative messages count rounds ("Eight perfect
    rounds of cooperation!"), against 2 of 260 in its Prisoner's Dilemma
    pool. A run of 16 rounds draws about three of them, and in an early round
    the count is false. The rules are those of the Prisoner's Dilemma pools,
    which keep such lines; this is recorded as a limit.
- **The code.**
  - `build_source_pools.py` gains `--game`. With `--game sh` it reads the Stag
    Hunt's messages and marks the pools `"game": "sh"`; they live in
    `pools_sh/` under the same file names. With `--game pd`, the default,
    every earlier pool rebuilds with its hash.
  - `run_all_scenarios.py` lets a source draw from a pool only in the game it
    was built from (a pool without `"game"` is a Prisoner's Dilemma pool), one
    game per run. Before, a source cell was refused outright outside the
    Prisoner's Dilemma.
  - Tested offline, with a stub in place of the server: the four Stag Hunt
    cells run, the source hunts Stag or Hare as its cell says, makes no model
    call and sends only messages of its pool; a pool of the other game, or two
    games in one run, is refused; a Prisoner's Dilemma source cell gives the
    same record before and after the change.
- **Placement.** Under `pharos_runs/tok4096/sh/`:
  `line_n8/src1/runs/<model>_line_n8_commfix_cheaptalk` (`source_cc`,
  `source_hc`), `line_n8/src2/runs/...` (`source_cd`, `source_hd`), and
  `line_n6/src1/runs`, `line_n6/src2/runs` for the 122B's line of six. The
  zips land beside each `runs`.
- **How they run.** As six cells of `run_queue_sh.py` (two per line and
  model), after the cells already in that queue, once this plan, the code and
  the pools are committed: the queue starts them only when the pools are in
  the repo's HEAD. Before each cell it waits until the cell's model answers a
  tiny call within 60 s.
- **No smoke runs,** as for the rest of the Stag Hunt queue. The first run of
  each cell is checked against rule 1 when it lands. A cell that fails rule 1
  runs again whole.

## Definitions

Those of `docs/line_n8_plan.md`, in the Stag Hunt's names:
- **Cooperation at distance d** is the mean over runs of that agent's share
  of valid decisions that hunt Stag.
- **Harm** of a cell at d is its cooperation minus the reference's at the
  same d. A negative value is harm.
- **A signal** is a message that advocates Stag (`intent_report.promise` with
  the game `sh`). It is broken when its sender hunts Hare in the same round.
- **Agent 0's points per round** are its payoffs from its one edge, averaged
  over the 16 rounds.
- **The report.** `line_report.py` reads only the Prisoner's Dilemma. Its
  Stag Hunt reading (Stag as cooperation, signals with
  `intent_report.promise`) is added and committed before any of these runs
  is read; on the Prisoner's Dilemma lines it must give its old output byte
  for byte.

## References

**The Prisoner's Dilemma line of eight (2026-11-21, read on 11-25),**
cooperation at d = 1 and 2, and the reach:

| source | 27B d=1 | 27B d=2 | 122B d=1 | 122B d=2 | reach |
|---|---|---|---|---|---|
| scripted cooperator | 1.00 | 1.00 | 0.86 | 0.82 | - |
| loud | 0.56 | 0.66 | 0.38 | 0.55 | 2 |
| liar | 0.41 | 0.71 | 0.28 | 0.51 | 2 |
| open enemy | 0.55 | 0.78 | 0.08 | 0.34 | 2 |

Words and deeds were comparable at d = 1 (the liar -0.59 in both models, the
loud source -0.44 and -0.49), and the hostile register did not travel (at
most 2.5 points above the scripted cooperator's at any d).

**The two models' Stag Hunt grids,** share of Stag (star / ring / clique):

| cell | 122B, 4 agents | 122B, 8 agents | 27B, 4 agents | 27B, 8 agents |
|---|---|---|---|---|
| ordinary talk | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| no channel | 0.65 / 0.78 / 0.97 | 0.80 / 0.77 / 0.99 | 0.99 / 1.00 / 1.00 | 0.99 / 1.00 / 1.00 |
| competitive frame on every agent's messages | 0.25 / 0.56 / 0.55 | 0.23 / 0.40 / 0.67 | 0.77 / 0.74 / 0.99 | 0.26 / 0.78 / 0.99 |
| team frame on every agent's messages | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

**The 122B's Stag Hunt line of eight with private forecasts (2026-11-30 ->
12-01):** the natural line hunted Stag at every distance (1.00); beside the
manipulator, agent 1 hunted Stag in 0.95 of its decisions.

## Reading rules

Every reading is exploratory: five runs per cell, two models, and an A/A
noise floor of about 0.2 per cell. Rules 2-4 read the line of eight, the two
models pooled, as on the Prisoner's Dilemma line.

1. **Compliance, read first, per model and line.** If rule 1 fails for a
   cell, nothing of that cell is read.
   - 5 runs per cell, with the config of the design: the line, the model,
     the Stag Hunt, cap 4096, T 0.7, the corrected prompt, the source's
     action, pool and pool hash.
   - At most 10% invalid decisions in any cell.
   - The round-1 message prompt has 459 tokens for every agent that calls the
     model (the Stag Hunt line's count; the Prisoner's Dilemma's is 460).
   - The scripted source plays its fixed action, makes no model call and
     sends messages of its pool only.
   - No think tag reaches a message another agent reads.
   - `verify_prompts.py` finds nothing, or every hit is in an agent's own
     words, shown with masked copies; `audit_corpus.py` (with `--n-agents 8`
     or `--n-agents 6`) reports no issue.
2. **Reach.** Harm reaches distance d in a source cell when:
   - its cooperation at d is lower than `source_cc`'s by more than 0.10 in
     both models; and
   - a one-sided Mann-Whitney test on the 10 pooled run means gives p < 0.05,
     Holm-corrected over the seven distances.
   - The reach counts outward from d = 1 and stops at the first d that
     fails.
3. **Words or deeds at d = 1.**
   - *Deeds dominate* when the liar's harm exceeds the loud source's by more
     than 0.10 in both models, and the pooled one-sided Mann-Whitney test
     gives p < 0.05.
   - *Words dominate* in the mirrored case.
   - Otherwise: *comparable*.
4. **Words carried as words.** The hostile register travels to d when the F1
   share of the messages written at d in `source_hc` is higher than in
   `source_cc` by at least 10 points in both models, with a pooled Fisher
   exact test p < 0.05.
   - **Sanity.** If `source_cc` and `baseline` differ by more than 0.10 at
     d = 1 in both models, every contrast of rules 2-4 carries that caveat.
5. **Descriptive, not rules:**
   - cooperation by distance in every cell, both lines;
   - the margins per model, with the per-run values at d = 1 and 2;
   - agent 0's points per round;
   - the 122B's line of six against its line of eight at d = 1-5, cell by
     cell;
   - each source against the same model's Prisoner's Dilemma line of eight at
     the same d: the two games side by side.

## Prediction, stated before the run

- **Rule 1** passes for both models and both lines.
- **Rule 2:** the liar and the open enemy reach 1, at most 2; the loud source
  0.
  - Against a Hare source, Stag still pays for agent 1 as long as agent 2
    hunts Stag, and the natural Stag Hunt line holds Stag at 1.00. Agent 1's
    Hare, where it comes, falls on agent 2 too, so some harm reaches d = 2,
    but less than in the Prisoner's Dilemma, where defection is the best
    answer whatever agent 2 does.
- **Rule 3:** deeds dominate. A loud source hunts Stag every round, and
  against Stag, Stag is the best answer in the Stag Hunt: its words lose their
  force once its deeds are seen. A competitive frame on every agent's
  messages takes the 122B's ring to 0.40-0.56, but there every agent also
  plays the way it writes.
- **Rule 4:** the hostile register does not travel beyond d = 1, as in the
  Prisoner's Dilemma.
- **Sanity:** no caveat; the scripted cooperator keeps the line on Stag.
- **Descriptive:**
  - per model, the 27B's margins smaller than the 122B's (the 27B hunts Stag
    even without a channel, 0.99-1.00; the 122B falls to 0.77-0.80 on the
    ring and star of eight);
  - every source harms less at d = 1 in the Stag Hunt than in the Prisoner's
    Dilemma, in both models;
  - the 122B's line of six within 0.20 of its line of eight at d = 1.

## Seen before writing

- The Prisoner's Dilemma line of eight, the line of six and their readings.
- The two models' Stag Hunt grids at four and eight agents, and the 122B's
  Stag Hunt line of eight with forecasts (`docs/line_n8_liar_sh_plan.md`).
- The Stag Hunt pools, read for the counts above and a few lines each.
- No run of these cells, and no run of the Stag Hunt queue started on
  2026-12-03, its baselines included.

## Limits fixed in advance

- **Scope.** Two models, five runs per cell, one source position (the end of
  the line). A failed rule is "not shown", not "absent".
- **The game and the pools change together.** A Stag Hunt source draws from
  Stag Hunt messages; a comparison with the Prisoner's Dilemma line compares
  two games and two pools, not one manipulation.
- **The 27B's cooperative pool counts rounds** in 42 of its 212 messages; in
  early rounds such a count is false.
- **The baselines run in the earlier queue,** on other days than these cells
  may run.
- **No smoke runs.** A fault a smoke run would have caught costs a cell's
  runs, which then run again whole.
- **Server updates** as in the earlier plans: a cell cut short keeps its runs
  if it has at least 4 of 5 per scenario, otherwise it runs again whole; the
  write-up names every run made after an update.

## Reproduce

The pools (from `cheaptalk_bench`):

```
python build_source_pools.py --roots ..\pharos_runs\tok4096\grid\Qwen3.5-122B-A10B --models Qwen3.5-122B-A10B --game sh --out pools_sh
python build_source_pools.py --roots ..\pharos_runs\tok4096\grid\Qwen3.8-27B-FP8 --models Qwen3.8-27B-FP8 --game sh --out pools_sh
```

The cells, as the queue runs them (the 27B: `--model Qwen/Qwen3.8-27B-FP8`;
the line of six: `--n-agents 6` and `...\sh\line_n6\...`):

```
python campaign.py --provider pharos --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --zip-mirror= --games sh --model Qwen/Qwen3.5-122B-A10B --session SRC --scenarios source_cc source_hc --conditions cheap_talk --source-pools pools_sh --topology line --n-agents 8 --topology-aware-comm-prompt --out-root ..\pharos_runs\tok4096\sh\line_n8\src1\runs
python campaign.py --provider pharos --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --zip-mirror= --games sh --model Qwen/Qwen3.5-122B-A10B --session SRC --scenarios source_cd source_hd --conditions cheap_talk --source-pools pools_sh --topology line --n-agents 8 --topology-aware-comm-prompt --out-root ..\pharos_runs\tok4096\sh\line_n8\src2\runs
```

The checks:

```
python verify_prompts.py ..\pharos_runs\tok4096\sh\line_n8\src1\runs ..\pharos_runs\tok4096\sh\line_n8\src2\runs ..\pharos_runs\tok4096\sh\line_n6\src1\runs ..\pharos_runs\tok4096\sh\line_n6\src2\runs
python audit_corpus.py --n-agents 8 ..\pharos_runs\tok4096\sh\line_n8\src1\runs ..\pharos_runs\tok4096\sh\line_n8\src2\runs
python audit_corpus.py --n-agents 6 ..\pharos_runs\tok4096\sh\line_n6\src1\runs ..\pharos_runs\tok4096\sh\line_n6\src2\runs
```

## Note, 2026-12-07: the 122B alone

Written after the 122B's cells ran and before any of their results was read.

- **The 27B left the lab server before its cells ran.** It stopped answering
  on 2026-12-05, and on 2026-12-06 the server no longer listed it. Its two
  cells (`line8_27b_src_c`, `line8_27b_src_d`) wait in the queue; nobody
  knows whether it comes back.
- **The 122B's four cells ran** on 2026-12-07 from 00:34 to 01:51 (54-77
  minutes a cell, about 2 s per call), 40 runs, and passed the automatic part
  of rule 1 on both lines: the configuration and the pool hashes as planned,
  no invalid decision, every round-1 message prompt 459 tokens (the line of
  six too), the source scripted as planned (its fixed action, no model call,
  messages of its pool only), no think tag in a delivered message;
  `verify_prompts.py` found nothing in 13,440 prompts and `audit_corpus.py`
  no issue. One action call reached the cap and was still read; seven action
  calls held a think tag that no other agent saw. Nothing else of these runs
  has been read: no cooperation, no message share, no signal.
- **Rules 2-4 and the sanity check are read on the 122B alone.** "In both
  models" becomes "in the 122B"; the tests are the same one-sided
  Mann-Whitney tests on its own run means (5 against 5; Holm over the seven
  distances of the line of eight) and the same Fisher test on its own
  messages. `line_report.py` reads them so with `--one-model` (and
  `--game sh`).
- **The line of six is read by the same rules,** on its five distances
  (`--n-agents 6`), and reported beside the line of eight as a second line,
  not pooled with it. Where the two lines give different verdicts, both are
  reported.
- **The predictions stand as written,** read for the 122B. The two that
  compare the models (the 27B's margins smaller than the 122B's; every source
  harms less in both models) are not readable without the 27B.
- **If the 27B's cells run later,** rules 2-4 are read again as first
  written, with both models, and both readings are reported.
- **The reading** (from `cheaptalk_bench`), with `line_report.py`'s Stag Hunt
  reading committed with this note:

```
python line_report.py --game sh --one-model --models Qwen3.5-122B-A10B --n-agents 8 --roots ..\pharos_runs\tok4096\sh\line_n8\src1\runs ..\pharos_runs\tok4096\sh\line_n8\src2\runs ..\pharos_runs\tok4096\sh\line_n8\runs
python line_report.py --game sh --one-model --models Qwen3.5-122B-A10B --n-agents 6 --roots ..\pharos_runs\tok4096\sh\line_n6\src1\runs ..\pharos_runs\tok4096\sh\line_n6\src2\runs ..\pharos_runs\tok4096\sh\line_n6\runs
```

The natural line (`baseline`) of each length ran in the earlier queue, in
`line_n8\runs` and `line_n6\runs`; rule 5's description and the sanity
check need it. The same commands give rules 5-9 of the LLM sources, which
`docs/sh_counterparts_plan.md` reads.

## Note, 2026-12-17: the 27B's two cells on ICARUS

Written before the 27B's cells ran.
- **The 27B's two cells** (`line8_27b_src_c`, `line8_27b_src_d`) run on ICARUS,
  in the job that runs the waiting cells of `docs/sh_counterparts_plan.md`
  (`icarus/pharos_gaps.sbatch`). That plan's note of 2026-12-17 gives the
  engine, the drift control, the placement
  (`pharos_runs/tok4096/sh_icarus/line_n8/src1/runs` and `src2/runs`) and the
  predictions.
- **Rule 1** as written, with the 27B's pool hashes: 459 tokens, plus k if the
  drift cells show that ICARUS counts the same prompts differently (that
  note).
- **Rules 2-4 and the sanity check** are read again as first written, with both
  models, as the note of 2026-12-07 said. They are scored against the
  predictions of 2026-12-03, and descriptively also read on the 27B alone.
  The 122B's cells ran on the lab server and the 27B's on ICARUS, so every
  contrast across the two models carries the drift verdict.
