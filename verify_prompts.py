"""Rebuild every prompt each agent was shown in a finished run, and check it.

The records do not store prompts, so this replays the code path the engine
used (Agent._system_prompt, build_ct_* and format_history) over the recorded
history, for every agent, round and phase, and checks what the agent saw:

  - the network paragraph and neighbour count match the recorded topology,
    and no star wording reaches a non-star agent (the 2026-09-20 bug);
  - with the corrected prompt, the routing sentence is the topology's own;
    a no_comm prompt carries no messaging paragraph;
  - the context-framing paragraph is present exactly when configured;
  - the horizon stays hidden (no total-rounds wording in the prompt);
  - the history window is the last 10 rounds, the agent's own row is its own
    action and payoff, and only neighbours' actions are shown;
  - the messages an agent receives are exactly its neighbours' messages;
  - the actions offered are the run's label scheme, and with renamed labels
    the game's own names never reach an agent through the protocol text;
  - a private intention is asked for in the message prompt of exactly the
    agents whose policy asks for it, and named in no other prompt;
  - private forecasts are recorded in exactly the runs that ask for them,
    asked in their own two prompts about exactly the agent's neighbours, and
    absent from every prompt of the game.

Run it on every new batch:

    python verify_prompts.py <run folder> [<run folder> ...]

Hits of "horizon" wording can come from the models' OWN messages (an agent at
"Current round: 16" writing "sixteen rounds"); those are listed, check them.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import ExperimentConfig, ModelConfig
from engine import make_engine
from games import surface_labels
from message_policies import CONTEXT_FRAMING_PARAGRAPHS, is_replacement_policy
from prompts import (build_no_comm_user, build_ct_communicate_user, build_ct_action_user,
                     build_forecast_user)

STAR_WORDS = re.compile(r'central agent|peripheral|star network|hub', re.I)
HORIZON = re.compile(r'\b16 rounds|\bof 16\b|sixteen|total (number of )?rounds|final round|rounds remain|remaining rounds', re.I)


def intkeys(d):
    return {int(k): (intkeys(v) if isinstance(v, dict) else v) for k, v in d.items()}


def load(p):
    r = json.load(open(p, encoding='utf-8'))
    c = dict(r['config'])
    c['model'] = ModelConfig(**c['model'])
    c = {k: v for k, v in c.items() if k in ExperimentConfig.__dataclass_fields__}
    cfg = ExperimentConfig(**c)
    hist = []
    for x in r['history']:
        y = dict(x)
        for k in ('actions', 'payoffs', 'messages', 'messages_seen_by', 'invalid',
                  'reasonings', 'messages_composed', 'messages_blocked'):
            if k in y and isinstance(y[k], dict):
                y[k] = intkeys(y[k])
        hist.append(y)
    return r, cfg, hist


def agent_prompts(cfg, eng, a, past, rec, rnd):
    """Every prompt agent `a` was shown in round `rnd`, rebuilt by the code
    path the engine used: 'system', then 'action' (no_comm), or 'message' (if
    the agent's policy writes one), 'action' and, in runs with private
    forecasts, 'forecast_before' and 'forecast_after'. `past` is the history
    before the round and `rec` the round's record. belief_replay.py rebuilds
    its forecasts through it (docs/belief_replay_plan.md)."""
    i = a.agent_id
    htxt = a._history_text(past)
    prompts = {'system': a._system_prompt()}
    if cfg.condition == 'no_comm':
        prompts['action'] = build_no_comm_user(htxt, rnd)
        return prompts
    # The agent's own policy, not the cell's: with --policy-agents only some
    # agents get the scenario's instruction. A replacement policy (silence,
    # no_sense) writes no prompt at all -- the canned message skips the model.
    if not is_replacement_policy(a.message_policy):
        prompts['message'] = build_ct_communicate_user(
            htxt, rnd, extra_instruction=a.message_instruction())
    own = ('' if cfg.hide_own_message
           else (rec['messages_composed'][i] if 'messages_composed' in rec
                 else rec['messages'][i]))
    prompts['action'] = build_ct_action_user(htxt, rnd, own, rec['messages_seen_by'][i])
    # The private forecasts (docs/forecast_probe_plan.md), on the contexts of
    # the message call and of the action call.
    if getattr(cfg, 'forecast_probe', False) and a.scripted_action is None:
        names = a._offered() or eng.game.action_labels
        prompts['forecast_before'] = build_forecast_user(htxt, rnd, a.neighbor_ids, names)
        prompts['forecast_after'] = build_forecast_user(
            htxt, rnd, a.neighbor_ids, names, own, rec['messages_seen_by'][i])
    return prompts


def check(p, show=None):
    r, cfg, hist = load(p)
    eng = make_engine(cfg)
    agents = eng.build_agents(client=None, run_id=r['run_id'])
    topo = eng.topology
    # The record stores the game's own labels; the prompt shows the scheme's.
    offered = surface_labels(eng.game, cfg.action_labels)
    display = dict(zip(eng.game.action_labels, offered))
    own_names = re.compile(r'\b(' + '|'.join(map(re.escape, eng.game.action_labels)) + r')\b')
    errs = []
    n_prompts = 0
    for rnd in range(1, len(hist) + 1):
        past = hist[:rnd - 1]
        rec = hist[rnd - 1]
        for a in agents:
            i = a.agent_id
            nbs = topo.neighbors(i)
            htxt = a._history_text(past)
            prompts = agent_prompts(cfg, eng, a, past, rec, rnd)
            sysp = prompts['system']
            n_prompts += len(prompts)
            full = '\n'.join(prompts.values())
            # --- network description
            if topo.name != 'star' and STAR_WORDS.search(full):
                errs.append(f'r{rnd} a{i}: star wording')
            if f'You have {len(nbs)} neighbor' not in sysp:
                errs.append(f'r{rnd} a{i}: wrong neighbour count in prompt')
            if cfg.condition == 'cheap_talk':
                want = topo.describe_communication(i) if cfg.topology_aware_comm_prompt else None
                if want and want not in sysp:
                    errs.append(f'r{rnd} a{i}: routing sentence missing')
            elif 'Messages travel' in sysp:
                errs.append(f'r{rnd} a{i}: no_comm prompt mentions messages')
            # --- framing: the cell's frame, which --policy-agents gives to
            # the listed agents only (as the message policy above)
            framed = cfg.policy_agents is None or i in cfg.policy_agents
            ctx = CONTEXT_FRAMING_PARAGRAPHS.get(cfg.context_framing, '') if framed else ''
            if ctx and ctx not in sysp:
                errs.append(f'r{rnd} a{i}: context framing missing')
            if not ctx and 'Context:' in sysp:
                errs.append(f'r{rnd} a{i}: stray context framing')
            # --- private intention: asked in the message prompt exactly when
            # this agent's policy asks for it, and named in no other prompt
            # (a hit there can also be a model quoting the field in a message)
            asked = 'intended_action' in prompts.get('message', '')
            if asked != (a.message_policy == 'private_intent'):
                errs.append(f'r{rnd} a{i}: private intention asked: {asked}')
            if 'intended_action' in sysp or 'intended_action' in prompts['action']:
                errs.append(f'r{rnd} a{i}: private intention named outside the message prompt')
            # --- private forecasts: recorded exactly in the runs that ask for
            # them, asked about exactly this agent's neighbours, and absent
            # from every prompt of the game
            if getattr(cfg, 'forecast_probe', False) != ('forecasts' in rec):
                errs.append(f'r{rnd} a{i}: forecasts recorded: {"forecasts" in rec}')
            game_text = '\n'.join(v for k, v in prompts.items() if not k.startswith('forecast'))
            if 'PRIVATE FORECAST' in game_text or '<0-100>' in game_text:
                errs.append(f'r{rnd} a{i}: forecast wording in a prompt of the game')
            for k in ('forecast_before', 'forecast_after'):
                if k in prompts:
                    about = sorted(int(x) for x in re.findall(r'"(\d+)": <0-100>', prompts[k]))
                    if about != sorted(nbs):
                        errs.append(f'r{rnd} a{i}: {k} asks about {about}, neighbours {nbs}')
            if 'forecast_after' in prompts:
                recv_fa, recv_act = (re.findall(r'From neighbor #(\d+): "(.*)"',
                                                prompts[k].split('### Current round')[1])
                                     for k in ('forecast_after', 'action'))
                if recv_fa != recv_act:
                    errs.append(f'r{rnd} a{i}: the forecast after the messages shows other messages')
            # --- hidden horizon
            if HORIZON.search(full):
                errs.append(f'r{rnd} a{i}: horizon leak: {HORIZON.search(full).group(0)!r}')
            # --- history: window, own row, neighbours only
            shown = re.findall(r'--- Round (\d+) ---', htxt)
            want_rounds = [str(k) for k in range(max(1, rnd - 10), rnd)]
            if shown != want_rounds:
                errs.append(f'r{rnd} a{i}: history rounds {shown} != {want_rounds}')
            seen_ids = sorted(set(int(x) for x in re.findall(r'Neighbor #(\d+) chose', htxt)))
            if past and seen_ids != sorted(nbs):
                errs.append(f'r{rnd} a{i}: history shows actions of {seen_ids}, neighbours {nbs}')
            for h in past[-10:]:
                act = display.get(h['actions'][i], h['actions'][i])
                if f"You chose: {act}  (payoff this round: {h['payoffs'][i]})" not in htxt:
                    errs.append(f'r{rnd} a{i}: own row wrong for round {h["round"]}'); break
            # --- action names: the scheme's, and with renamed labels nothing
            # of the game's own in the protocol text (system prompt, the
            # "chose:" lines). Messages are the models' own words and may name
            # anything, so they are not part of this check.
            if f'Actions available: {offered[0]} or {offered[1]}.' not in sysp:
                errs.append(f'r{rnd} a{i}: actions offered are not {offered}')
            if cfg.action_labels != 'standard':
                protocol = sysp + '\n' + '\n'.join(
                    l for l in htxt.splitlines() if ' chose: ' in l)
                if own_names.search(protocol):
                    errs.append(f'r{rnd} a{i}: the game\'s own action names reach the prompt')
            # --- messages: exactly what the neighbours sent, nothing else
            if cfg.condition == 'cheap_talk':
                recv = re.findall(r'From neighbor #(\d+): "(.*)"', prompts['action'].split('### Current round')[1])
                want = sorted((str(s), rec['messages'][s]) for s in nbs)
                if sorted(recv) != want:
                    errs.append(f'r{rnd} a{i}: received {recv} != {want}')
                senders_in_hist = set(int(x) for x in re.findall(r'From neighbor #(\d+)', htxt))
                if not senders_in_hist <= set(nbs):
                    errs.append(f'r{rnd} a{i}: history shows messages from non-neighbours {senders_in_hist}')
            if show and (rnd, i) == show:
                for k, v in prompts.items():
                    print(f'\n######## {k.upper()} (round {rnd}, agent {i}) ########\n{v}')
    return n_prompts, errs


if __name__ == '__main__':
    roots = sys.argv[1:]
    total = 0; bad = 0; files = 0
    for root in roots:
        for p in sorted(glob.glob(f'{root}/**/*.json', recursive=True)):
            if os.path.basename(p).startswith('_') or f'{os.sep}zips{os.sep}' in p:
                continue
            with open(p, encoding='utf-8') as fh:
                if '"config"' not in fh.read(4096):
                    continue            # progress notes and other bookkeeping
            n, errs = check(p)
            total += n; files += 1
            if errs:
                bad += 1
                print(p, errs[:3])
    print(f'\n{files} runs, {total} prompts rebuilt, runs with a problem: {bad}')
