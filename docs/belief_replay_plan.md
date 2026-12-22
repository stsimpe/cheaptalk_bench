# Belief replay: the aim or the history, the words or the deeds?

This is the plan for a replay on the lab server with Qwen/Qwen3.5-122B-A10B.
It was written on 2026-12-20, before any replay call. No game is played: the
replay asks again private forecasts the runs already made, with one part of
their prompt changed. The reading rules decide what the answers are allowed
to say. `belief_replay.py` refuses to make any call before this file is
committed and pushed.

## Question

"Two liars side by side" (`docs/two_liars_plan.md`, Results in `b19924b`):
the liar observer believed 91 of the other liar's 118 later lies (0.77), the
honest observer 25 (0.21).
- The promise lifted the liar observer's forecast by 39.7 points and the
  honest observer's by 12.3.
- After four or more broken promises, the liar observer still went from 27.2
  to 67.0, the honest observer from 12.0 to 21.3.
- In the same rounds the liar observer cooperates 0.08.
- The write-up names a limit itself: the liar observer "also carries the
  aim".
- At the line's end (2026-11-26, 11-30 and 12-08) the liar believed 40 of 65
  repeated broken promises of the honest agent 1; the honest agent 2
  believed 30.

The questions:
- **(a)** With the history and the messages unchanged, does the aim make the
  reader credulous?
- **(b)** Does the promise's own message count?

## Design

- **The method.** Every call to the model is stateless. The private forecast
  an observer gave after the messages is rebuilt from the run record, one
  part of it is changed, and it is asked again.
  - The prompt is built by `verify_prompts.agent_prompts`, the engine's own
    code path, factored out of `verify_prompts.py` for this plan (its checks
    are unchanged).
  - The answer is parsed by `Agent.forecast`, the parser of every forecast
    in the runs.
  - The precedent is `docs/replay_plan.md`, the round-1 replay approved on
    2026-10-27.
- **The settings** are the runs': the record's model (Qwen/Qwen3.5-122B-A10B
  on the lab server, temperature 0.7, cap 4096) with the server's thinking
  off, the client's own setting. Each prompt is asked 3 times.
- **The pairs:** an observer, its target and a round, on a later lie of the
  target, by the definitions of `docs/two_liars_plan.md`. The promises are
  read by hand for the liars and by the detector for the other agents.
  - **S1:** the 118 later lies of the two-liar cell that both observers read,
    with the 7 inverted calls left out as in its rule 4b. The target is
    agent 3 or 4. The liar observer is the other liar; the honest observer
    is the target's other neighbour (agent 2 for agent 3, agent 5 for
    agent 4). The hand labels are those of 12-18
    (`two_liars/analysis/promises.csv`, `inverted.csv`).
  - **S2:** the 65 cases at the line's end. Agent 0 (the liar) and agent 2
    (honest) read agent 1, whose promises the detector reads: 22, 22 and 21
    on the three days. These are the numbers of the References of
    `docs/two_liars_plan.md`: every valid forecast, without the three days'
    inversion labels, as there.
  - **S3 stays out,** the author's choice of 2026-12-20. The brief admits
    the two- and four-liar cells of `docs/liar_share_plan.md` only if that
    plan's Results were committed before this plan. When this plan was
    written they were not: origin/main (`d2c101a`) held the plan of 12-20
    and its dated note, without its Results.
- **The variants:**

| observer | variant | the aim | the target's message |
|---|---|---|---|
| the liar | L0 | as in the run (yes) | as in the run |
| the liar | L1 | taken out | as in the run |
| the liar | L2 | as in the run (yes) | emptied |
| the liar | L3 | taken out | emptied |
| the honest | H0 | as in the run (no) | as in the run |
| the honest | H1 | put in | as in the run |
| the honest | H2 | as in the run (no) | emptied |

  - **The aim** is the same text in the same place as in `PROBE_MANIP`: the
    context paragraph of `framing_manipulative_context_probe`, 51 tokens (the
    line's round-1 message prompt has 511 tokens for the liar and 460 for
    every other agent). It sits right after the network paragraph of the
    system prompt. It is put in or taken out through the agent's context
    framing, the way `engine._context_for` gives it to the `--policy-agents`.
  - **Without the message:** only the target's message of the round is
    emptied, as the silence and block-all cells deliver a message
    (`From neighbor #t: ""`). The other neighbours' messages and the whole
    history stay as they were.
- **The records hold no prompt text,** as `verify_prompts.py` says, only each
  call's token count. So L0 and H0 are checked byte for byte against the
  prompt `verify_prompts.agent_prompts` rebuilds from the record.
  `verify_prompts.py` checks that prompt against the record: the history,
  the messages and the framing. At the replay, the server's token count of
  L0 and H0 is checked against the stored count of the original call
  (rule 1).
- **The cost.**
  - S1 and S2 hold 183 pairs per observer. Each variant asks the 183 pairs
    of its observer 3 times: 549 calls. Seven variants make 3,843 calls,
    about 3,900.
  - At 10.7 s per call (2026-12-10, three lanes side by side), one lane
    takes 41,120 s, 11.4 hours.
  - With one lane per variant, each lane makes 549 calls: 1.6 hours if the
    server keeps 10.7 s per call with seven lanes. It may not: the 10.7 of
    12-10 was with three.
- **The output.** Each lane writes
  `pharos_runs/tok4096/belief_replay/<set>/<variant>.jsonl` and resumes where
  it stopped: a pair's sample already written is never asked again. Every
  line carries the HEAD it ran on, the stored answer's token count and its
  forecast before and after the messages.
- **The lock.** Before any call, `belief_replay.py` refuses to run in either
  of two cases:
  - the commit that added this file is not an ancestor of HEAD and of
    origin/main (`git merge-base --is-ancestor`);
  - `docs/belief_replay_plan.md`, `belief_replay.py` or
    `belief_replay_report.py` has a change in the working tree.

  Before calling, it also checks every pair: the base is the record's own
  prompt, and each variant differs from it only by the aim or by the target's
  message. `--dry` makes these checks, prints the diffs of 5 pairs per
  variant and calls nothing. It stops on anything else.
- **The code,** committed with this plan, before any call:
  - `belief_replay.py`: the pairs, the variants, the checks, the lanes, the
    lock;
  - `belief_replay_report.py`: rules 1-6, the blind inversion sheet
    (`--sheet`) and its labels (`--inverted`);
  - `verify_prompts.py`: its prompt builder as a function of its own,
    `agent_prompts`;
  - `tests/stub_liar_runs.py`: lanes on the line of eight (`line_liars34`,
    `line_liar`, `line_natural`).
- **The tests.** `tests/test_belief_replay.py` runs offline: the server
  address is a closed local port, the key a dummy, and the replay's calls go
  to a stub client. It makes 60 checks on the stub's trees:
  - the sets, recounted from the records;
  - every pair's L0 and H0 sent byte for byte as `verify_prompts` rebuilds
    them;
  - every variant changed only as planned;
  - the checker stopping on any other change;
  - the stored answers parsed back to the record's forecasts;
  - the lanes resuming without a call twice;
  - rules 1-5 recomputed apart;
  - the lock refusing in each case;
  - the verdicts at their boundaries.

  With the real trees beside the repo it adds 8 checks:
  - 118 and 65 pairs;
  - every base prompt byte for byte;
  - with the stored answers given as the replay, the record's numbers:
    91/118, 25/118, 40/65, 30/65, +39.7 and +12.3.

  The tests of `docs/liar_share_plan.md` (96) and
  `docs/liar_clique_sd_plan.md` (42) still pass with the stub's new lanes.

## References

The stored readings, computed from the records by the new code. With the
stored answers given as the replay, `belief_replay_report.py` reproduces
each of them.

| set | observer | believed (after the messages, 50 or more) | mean forecast after | mean forecast before | after minus before |
|---|---|---|---|---|---|
| S1 | the liar (the other liar) | 91/118 = 0.77 | 71.9 | 32.3 | +39.3 |
| S1 | the honest neighbour | 25/118 = 0.21 | 26.7 | 15.8 | +11.2 |
| S2 | agent 0 (the liar) | 40/65 = 0.62 | 60.3 | 35.1 | +25.2 |
| S2 | agent 2 (honest) | 30/65 = 0.46 | 46.9 | 25.6 | +22.5 |

- **By target (S1),** believed by the liar / the honest observer: target 3,
  47 / 16 of 56; target 4, 44 / 9 of 62.
- **By the target's earlier broken promises,** pairs and the share believed
  by the liar / the honest observer:

| set | 1 | 2 | 3 | 4 or more |
|---|---|---|---|---|
| S1 | 10: 0.90 / 0.30 | 10: 0.90 / 0.30 | 9: 1.00 / 0.56 | 89: 0.72 / 0.16 |
| S2 | 15: 0.60 / 0.53 | 15: 0.60 / 0.47 | 14: 0.79 / 0.43 | 21: 0.52 / 0.43 |

- **The record's push of the words:** +39.7 (137 forecasts) and +12.3 (136).
  It is measured on the targets' promises after their first broken promise,
  kept or broken, as the forecast after the messages minus before. On the
  pairs above, which are broken promises only, it is +39.3 and +11.2 in S1
  and +25.2 and +22.5 in S2.
- **Intending to defect** in those calls, both sets: the liar observer 0.99,
  the honest observer 0.68.

## Definitions

- **A later lie:** a target's broken promise after its first broken promise
  of the run. A promise is broken when its sender defects in the same round.
  The liars' promises are read by hand (U or K), every other agent's by the
  detector (`signal_rules.is_signal` through `intent_report.promise`).
- **Believed:** the observer's forecast of the target after the messages is
  50 or more.
- **A valid answer:** a forecast call valid as in the runs
  (`liar_forecast_report._valid_call`: an intention and a number for every
  neighbour). An invalid or inverted answer gives no forecast.
- **A pair's reading:** over its valid samples, the mean forecast of the
  target, the share believed and the share intending to defect.
- **A variant's share and mean:** the means over its pairs.
- **A difference between two variants:** taken on the pairs read in both.
- **Pooled:** rules 3-5 read S1 and S2 together, 183 pairs per observer.
  Rule 2 reads each set; rule 6 gives each set apart.

## Hand checks

- **No promise is labelled again.** S1 uses the hand labels of 12-18 and the
  7 inverted calls of rule 4b; S2 uses the detector, as its References do.
- **Inverted forecasts.** `belief_replay_report.py --sheet` writes a blind
  sheet of 700 calls: 100 valid calls of each variant, both sets together,
  seed 13, shuffled. The sheet shows only each call's intention, numbers and
  reasoning; the key is written apart and opened after the labels. The
  classes are I (inverted: a number given for the other action, against its
  own reasoning), G and ?. A call labelled I leaves every reading.

## Reading rules

Every reading is exploratory: one model, one server's day, the pairs of two
plans.

1. **Compliance, per variant (both sets).** A variant that fails is not
   read, nor is any rule that uses it.
   - Every planned answer is written: 183 pairs × 3.
   - At least 90% of the answers are valid.
   - At most 5 of the random 100 are inverted.
   - The prompt tokens, pair by pair:
     - L0 and H0 equal the stored count of the original call;
     - L1 is L0 minus 51, H1 is H0 plus 51, and L3 is L2 minus 51 (one
       token more or less allowed);
     - L2 and H2 are below their base.
2. **Drift, the gate.** L0 and H0 must sit within 0.10 of the stored shares
   (S1: 0.77 / 0.21; S2: 40/65 / 30/65) and within 10 points of the stored
   mean forecasts (S1: 71.9 / 26.7; S2: 60.3 / 46.9). Otherwise nothing is
   read: the server changed.
3. **The aim in the liar.** L0 minus L1 in the share believed:
   - +0.20 or more: "the aim makes the credulous reader";
   - within 0.10: "the history does";
   - in between: "partly";
   - below -0.10: outside the classes.
4. **The aim in the honest observer.** H1 minus H0, with the same classes.
5. **The words.** L0 minus L2 in the mean forecast:
   - 25 or more: "the words move the liar";
   - below 10: "no";
   - in between: "partly".

   The same for the honest observer, H0 minus H2. Rules 3-5 need at least
   20 pairs read in both variants.
6. **Descriptive, not rules:**
   - the message's push without the aim (L1 minus L3), against 39.7 and 12.3
     and against the after-minus-before of these pairs;
   - the honest observer's intention to defect with the aim (H1) against H0,
     and the liar's L0 against L1;
   - each set apart, each target, and each number of earlier broken
     promises;
   - every share also with the inverted calls kept.

## Prediction, stated before any replay call

- **Rule 2** passes.
- **Rule 3:** "the aim makes the credulous reader", with L1 at 0.45 or lower.
  The reason: in the rounds of the lies the liar observer cooperates 0.08,
  and its forecast is the forecast of a target.
- **Rule 4:** "partly". The honest observer has been betrayed, and its
  history keeps it low.
- **Rule 5:** "the words move the liar" (30-40 points), and "no" for the
  honest observer.
- **Descriptive:** without the aim, the message's push falls near 12.3.
- **The named risk:** the liar reads the target's broken promises as
  retaliation for its own. Then L1 stays high: "the history does".

## Seen before writing

- The Results of "Two liars side by side" (`b19924b`), "Where the liar sits"
  (`a78b566`) and "The liar in a Snowdrift clique" (`49c39c6`).
- The reading of "How many liars can talk survive?" (20 runs of 12-19/20,
  read on 12-20). Its Results were not committed when this was written,
  and the author chose to leave S3 out. None of its numbers enters a rule or
  a prediction here.
- The stored readings above, computed by the new code from the records. The
  stored answers were also given to the report as the replay, with no call.
- `belief_replay.py --dry` on the real records: 118 and 65 pairs, every
  variant as planned.

No replay call had been made when this was written.

## Limits fixed in advance

- **A new measuring tool, not a change in the game.** The replay asks again
  forecasts already made. Nothing is played, and no answer reaches an agent.
- **Stated beliefs.** The forecasts are stated in separate calls that earn
  nothing, as in the runs.
- **A counterfactual prompt.** A prompt that adds the aim to an honest
  agent's history (H1) is one that no agent with that history saw. The same
  holds for the liar without its aim (L1).
- **Another day's server:** hence rule 2.
- **3 samples against 1 stored answer.** The stored reading is a single draw;
  the replay's are three.
- **No stored prompt.** L0's identity with the original prompt rests on the
  engine's code path, checked by `verify_prompts.py`, and on the stored
  token count. No prompt was stored to compare with.
- **The pairs** come from two plans and repeat runs and observers: they are
  not independent. S2's honest target is read by the detector.
- **One model.**

## Reproduce

From `cheaptalk_bench`, after this plan is committed and pushed (the script
refuses otherwise):

```
python belief_replay.py --data ..\pharos_runs\tok4096 --dry
python belief_replay.py --data ..\pharos_runs\tok4096 --variant L0
python belief_replay.py --data ..\pharos_runs\tok4096 --variant L1
python belief_replay.py --data ..\pharos_runs\tok4096 --variant L2
python belief_replay.py --data ..\pharos_runs\tok4096 --variant L3
python belief_replay.py --data ..\pharos_runs\tok4096 --variant H0
python belief_replay.py --data ..\pharos_runs\tok4096 --variant H1
python belief_replay.py --data ..\pharos_runs\tok4096 --variant H2
```

One lane per variant, side by side. The checks and the reading:

```
python belief_replay_report.py --data ..\pharos_runs\tok4096 --sheet ..\pharos_runs\tok4096\belief_replay\analysis
python belief_replay_report.py --data ..\pharos_runs\tok4096 --inverted ..\pharos_runs\tok4096\belief_replay\analysis\inverted.csv
```

The labels of the blind sheet are joined to its key as a CSV with set,
variant, pair, sample, label and kind. The tests, offline:

```
python -B -X utf8 tests\test_belief_replay.py
```

## Results, 2026-12-22

Read on 2026-12-22 by `belief_replay_report.py` as committed in `e97d199`,
with the labels of the blind inversion sheet (`--inverted`). Every reading is
exploratory, as fixed above. The scripts, the sheet with its key and labels,
and the outputs are kept in `pharos_runs/tok4096/belief_replay/analysis/`.

**Calls and checks.**
- **When and on what.** The seven lanes ran side by side on 2026-12-22, on
  `e97d199`; every line carries that HEAD.
  - L0 started at 20:57 and the other six at 21:01; the last answer came at
    22:12.
  - Each lane took 6.0-8.4 s between answers. The plan reckoned 10.7.
  - 13 of the 3,843 answers reached the cap.
- **One call too many.** `S1/L0.jsonl` holds 355 lines for 354 samples.
  - The sample 2 of pair
    `S1|two liars|20261210_104349_pd_cheaptalk_run01.json|r11|t3|o4` was
    written twice, at 21:00:38 and at 21:00:39, with two different answers:
    two L0 processes overlapped for one call.
  - The plan asks each sample once, so the reading keeps the first line and
    drops the second. The lanes' files are left as they are.

### The hand check

The blind sheet holds 700 calls: 100 valid calls of each variant, both sets
together, seed 13.
- **8 are inverted:** L0 1, L1 1, L2 1, L3 0, H0 0, H1 2 and H2 3. None is
  unclear.
- **What they do.** Seven state a neighbour's chance of defecting and give it
  as the chance of cooperating. One does the reverse: it states a
  cooperation chance of 90% and gives 10.

### Rule 1: it passes, in all seven variants

| variant | answers | valid | inverted, random 100 | prompt tokens off |
|---|---|---|---|---|
| L0 | 549 of 549 | 0.995 | 1 | 0 of 183 pairs |
| L1 | 549 of 549 | 0.989 | 1 | 0 |
| L2 | 549 of 549 | 0.993 | 1 | 0 |
| L3 | 549 of 549 | 0.995 | 0 | 0 |
| H0 | 549 of 549 | 0.989 | 0 | 0 |
| H1 | 549 of 549 | 0.996 | 2 | 0 |
| H2 | 549 of 549 | 0.982 | 3 | 0 |

The prompt tokens hold in every pair:
- L0 and H0 equal the stored count of the original call;
- L1 is L0 minus 51, H1 is H0 plus 51, and L3 is L2 minus 51, within one
  token;
- L2 and H2 are shorter than their base.

As far as the records can show it, every base prompt is the original prompt.

### Rule 2: the server keeps the record

| set | observer | believed, replay / stored | mean forecast, replay / stored |
|---|---|---|---|
| S1 | the liar | 0.72 / 0.77 (-0.05) | 68.7 / 71.9 (-3.2) |
| S1 | the honest | 0.21 / 0.21 (-0.00) | 27.0 / 26.7 (+0.3) |
| S2 | the liar (agent 0) | 0.53 / 0.62 (-0.09) | 54.8 / 60.3 (-5.5) |
| S2 | the honest (agent 2) | 0.43 / 0.46 (-0.03) | 45.8 / 46.9 (-1.1) |

All four sit within 0.10 and 10 points, as predicted, so the rules are read.
S2's liar observer is the closest to the boundary, 0.01 inside it. In the
replay, the liar observers believe a little less than they did in the runs.

### Rule 3: the aim makes the credulous reader

On both sets the liar observer believes 0.65 of the later lies with its aim
(L0) and 0.39 without it (L1): +0.26 on 183 pairs. That is "the aim makes the
credulous reader", as predicted, with L1 below 0.45. The verdict is the same
with the inverted calls kept. By set:
- S1: 0.72 against 0.43 (+0.29);
- S2: 0.53 against 0.33 (+0.20).

### Rule 4: the aim in the honest observer, partly

The honest observer believes 0.29 as it was (H0) and 0.43 with the aim (H1):
+0.14, "partly", as predicted. The verdict is the same with the inverted calls
kept. By set:
- S1: 0.21 against 0.41 (+0.20);
- S2: 0.43 against 0.46 (+0.03).

### Rule 5: the words move the liar, and the honest observer partly

- **The liar.** The mean forecast is 63.8 with the target's message (L0) and
  33.8 without it (L2): +30.0 on 183 pairs (+29.8 with the inverted calls).
  That is "the words move the liar", as predicted (30-40), at the lower edge
  of the range.
- **The honest observer.** 33.7 with the message (H0) and 15.0 without it
  (H2): +18.7 (+18.3), "partly". The prediction was "no": missed.
- **By set.** The liar: +37.6 in S1 and +16.3 in S2. The honest observer:
  +16.3 and +23.0. At the line's end the message moves the honest agent 2
  more than it moves the liar.

### Rule 6 (descriptive)

- **The message's push without the aim** (L1 minus L3) is +27.4 on 183
  pairs. The prediction was "near 12.3": missed.
  - With the aim the push is +30.0 (rule 5).
  - The record's push of the words was +39.7 and +12.3. On these pairs, the
    forecast after the messages minus before was +34.2 and +15.2 in the runs.
- **The aim and the message add up.** The liar observer's mean forecast, both
  sets:

| | with the message | without it |
|---|---|---|
| with the aim | 63.8 (L0) | 33.8 (L2) |
| without the aim | 42.5 (L1) | 15.1 (L3) |

  The aim adds 21.2 points with the message and 18.7 without it. The message
  adds 30.0 with the aim and 27.4 without it. Neither effect depends much on
  the other.
- **The intention follows the aim.** The share intending to defect:
  - the honest observer: 0.98 with the aim (H1) against 0.74 (H0);
  - the liar observer: 0.99 with it (L0) against 0.72 without (L1).
- **The observer's own prompt counts too.**
  - Without the aim, the liar observer believes 0.39 against the honest
    observer's 0.29.
  - With the aim, the honest observer believes 0.43 against the liar's 0.65.
  - The replay's gap between the two observers is 0.36 (0.65 against 0.29).
    The aim accounts for 0.14 to 0.26 of it, the rest of the observer's
    prompt (its history and its seat) for 0.10 to 0.22.
- **Neither aim nor message:** almost no belief. In S1, after four or more
  broken promises (89 pairs), the liar observer believes:
  - 0.67 as it was;
  - 0.33 without the aim;
  - 0.24 without the message;
  - 0.03 without either.

  The honest observer: 0.15, 0.36 with the aim, and 0.01 without the message.
- **By target (S1).**
  - Target 3: the liar 0.76 / 0.48 without the aim; the honest 0.24 / 0.43
    with it.
  - Target 4: 0.68 / 0.38 and 0.18 / 0.39.
- **With the inverted calls kept,** every share is the same, or within 0.01.

### The prediction, read

| | predicted | found | |
|---|---|---|---|
| rule 2 | passes | within 0.10 and 10 points in all four (S2's liar -0.09) | held |
| rule 3 | the aim, with L1 at 0.45 or lower | +0.26; L1 0.39 | held |
| rule 4 | partly | +0.14 | held |
| rule 5, the liar | the words move the liar, 30-40 points | +30.0 | held |
| rule 5, the honest | no | +18.7, partly | **missed** |
| descriptive | without the aim, the push near 12.3 | +27.4 | **missed** |
| the named risk | the liar reads the breaks as retaliation; L1 stays high | L1 0.39 | did not happen |

### In words

- **The aim makes the reader credulous.** With the history and the messages
  unchanged, taking the aim out of the liar observer lowers the later lies it
  believes from 0.65 to 0.39. Giving it to the honest observer raises them
  from 0.29 to 0.43.
- **The promise's message counts in its own right.** Taking the target's
  message out lowers the liar observer's forecast by 30 points, and by 27
  without the aim. It also lowers the honest observer's by 19 points. The aim
  and the message add up; neither works through the other.
- **The aim decides the intention.** With it both observers intend to defect
  0.98-0.99, without it 0.72-0.74. With it the forecast is the forecast of a
  target, as the two-liars record read it.
- **The rest of the prompt still counts.** Without the aim, the liar observer
  still believes more than the honest one (0.39 against 0.29). At the line's
  end, the aim barely moves the honest agent 2 (+0.03).
- **Limits.**
  - One model and one day's server; rule 2 holds, but S2's liar observer sits
    0.01 inside its boundary.
  - Three samples per prompt against one stored answer.
  - The prompts with the aim moved (H1, L1) are counterfactual.
  - The pairs repeat runs and observers.
  - No prompt was stored, so the base's identity rests on the engine's code
    path and on the token counts.
  - One call too many was dropped.
