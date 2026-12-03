"""Silent story repairs (the owner never sees warnings; every fix is logged to bounce/clips/job/repair_log.txt).

  normalize(plan)          Turkish animal names -> engine styles, unknown sets -> baseplate, missing bits filled in.
  add_intro(plan, core)    The opening every video gets: the characters walk toward the lens down the street, followed by
                           a crowd (owner's reference video), shot wide and low, then the normal cuts.
  repair(clip, py, log)    Runs the engine's own check, then fixes what the check reports by editing plan.json
                           (bodies that overlap, crowds packed too tight, faces turned away) and checks again.

The camera problems (face turned away, something in front of the lens, head cut off, a named object never shown) are
solved inside the engine's plan_story.py (camera scorer + prop framing); this file only repairs the staging itself."""
import json, os, re, subprocess, sys

ANIMALS = {                                          # what a story may say -> engine creature style
    'kedi': 'cat', 'martı': 'seagull', 'marti': 'seagull', 'tavuk': 'chicken', 'horoz': 'rooster', 'ördek': 'duck',
    'ordek': 'duck', 'koyun': 'sheep', 'keçi': 'goat', 'keci': 'goat', 'inek': 'cow', 'eşek': 'donkey', 'esek': 'donkey',
    'at': 'horse', 'tavşan': 'rabbit', 'tavsan': 'rabbit', 'kaplumbağa': 'turtle', 'kaplumbaga': 'turtle',
    'köpek': 'dog', 'kopek': 'dog', 'güvercin': 'pigeon', 'guvercin': 'pigeon', 'hindi': 'turkey',
}
OUTDOOR = {'school_front', 'driveway', 'park', 'playground', 'baseplate', 'baseplate_night'}
MOVING = {'walk', 'run', 'scurry', 'carry', 'fall', 'fall_back', 'drop', 'jump', 'hop', 'sit', 'lie', 'sleep', 'ride',
          'slide', 'sink', 'pop', 'fly', 'turkey', 'unturkey', 'give', 'help_up', 'get_up'}


def _num_at(v):
    """Rough seconds from beat start for an 'at' value (numbers are seconds, wN is about N * 0.4 s)."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r'w(\d+)', str(v).strip())
    return int(m.group(1)) * 0.4 if m else 0.0


def normalize(plan, known_sets=None, log=print):
    for b in plan.get('beats', []):
        for tk in b.get('turkeys', []) or []:
            st = str(tk.get('style', 'turkey'))
            head, sep, tail = st.partition(':')
            key = head.strip().lower().replace('İ', 'i').replace('I', 'ı')
            if key in ANIMALS:
                tk['style'] = ANIMALS[key] + sep + tail
                if ANIMALS[key] == 'pigeon' and 'scale' not in tk:
                    tk['scale'] = 0.35
                log('animal %r -> %s' % (head, tk['style']))
        if known_sets is not None and b.get('set') and b['set'] not in known_sets \
                and b['set'].replace('_night', '') not in known_sets:
            log('unknown set %r -> baseplate' % b['set'])
            b['set'] = 'baseplate'
    return plan


def add_intro(plan, setinfo=None, log=print):
    """Beat 0: the leader walks in from down the street with a crowd behind (see module doc). True when added."""
    beats = plan.get('beats') or []
    if not beats:
        return False
    b = beats[0]
    if b.get('intro') is False or b.get('followers') or b.get('set', 'baseplate') not in OUTDOOR:
        return False
    place = b.setdefault('place', {})
    names = sorted(set(place) | {d['who'] for d in b.get('do', []) if 'who' in d})
    if not names:
        return False
    leader = names[0]
    for d in b.get('do', []):
        if d.get('who') == leader and d.get('do') in MOVING and _num_at(d.get('at', 0)) < 2.0:
            log('intro skipped: %s already moves at the start' % leader)
            return False
    if leader in place and place[leader]:
        x, y = float(place[leader][0]), float(place[leader][1])
    else:
        k = names.index(leader)
        x, y = -3.5 * (len(names) - 1) / 2 + 3.5 * k, 0.0
    y0 = y - 13.0
    if setinfo is not None:
        try:
            st = setinfo.get(b.get('set', 'baseplate')).get('stage')
            if st:
                y0 = max(st[1] - 6.0, y0)          # open ground (road, lawn) continues a few studs behind the stage
        except Exception:
            pass
    if y - y0 < 6.0:
        return False
    place[leader] = [x, y0, 0.0]
    b.setdefault('do', []).insert(0, {'who': leader, 'do': 'walk', 'to': [x, y], 'at': 0})
    b['followers'] = [{'leader': leader, 'n': 8, 'cols': 4, 'gap': 2.3, 'row': 2.4, 'back': 3.2, 'gait': 'walk'}]
    b['intro'] = True
    if b.get('shots'):                                # explicit camera: wide opening first, the rest after it
        keep, last_early = [], None
        for sh in b['shots']:
            if _num_at(sh.get('at', 0)) >= 2.2:
                keep.append(sh)
            else:
                last_early = sh
        if last_early is not None and (not keep or _num_at(keep[0].get('at', 0)) > 2.4):
            keep.insert(0, dict(last_early, at=2.3))
        b['shots'] = [{'at': 0, 'on': leader, 'size': 'wide', 'height': 'ground', 'az': 0, 'move': 'push',
                       'amount': 0.12}] + keep
    log('intro added: %s walks in with a crowd' % leader)
    return True


def parse_check(text):
    """engine `check` output -> {beat index: [message, ...]} (only per-beat problem lines)."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r'^beat\s+(\d+)\s+b\d+\s', line)
        if m:
            cur = int(m.group(1)); continue
        if re.match(r'^beat\s+\d+\s', line):          # picture lines: not staging problems
            cur = None; continue
        if cur is not None and line.startswith('    - '):
            out.setdefault(cur, []).append(line[6:].strip())
    return out


def _default_xy(beat, name):
    who = sorted(set(beat.get('place', {})) | {d['who'] for d in beat.get('do', []) if 'who' in d})
    k = who.index(name) if name in who else 0
    return -3.5 * (len(who) - 1) / 2 + 3.5 * k, 0.0


def _fix_overlap(b, a, c, ov):
    """Two people overlap. A walker's whole path is shifted in depth, away from the other person; otherwise the two
    start marks are spread apart."""
    place = b.setdefault('place', {})
    for who, other in ((a, c), (c, a)):
        for d in b.get('do', []):
            if d.get('who') == who and d.get('do') in ('walk', 'run', 'scurry', 'carry') and d.get('to'):
                pl = list(place.get(who) or list(_default_xy(b, who)) + [0.0])
                oy = float((place.get(other) or list(_default_xy(b, other)) + [0.0])[1])
                dy = 2.8 if float(pl[1]) >= oy else -2.8
                pl[1] = float(pl[1]) + dy
                place[who] = pl
                d['to'] = [float(d['to'][0]), float(d['to'][1]) + dy]
                return True
    pa = list(place.get(a) or list(_default_xy(b, a)) + [0.0])
    pc = list(place.get(c) or list(_default_xy(b, c)) + [0.0])
    d = ov + 0.8
    if pa[0] <= pc[0]:
        pa[0] -= d / 2; pc[0] += d / 2
    else:
        pa[0] += d / 2; pc[0] -= d / 2
    place[a], place[c] = pa, pc
    return True


def _fix_back(b, who):
    pl = (b.get('place') or {}).get(who)
    if not pl or len(pl) < 3:
        return False
    yaw = float(pl[2])
    if abs(((yaw + 180) % 360) - 180) < 8:
        return False
    yaw = ((yaw + 180) % 360) - 180
    pl[2] = yaw - (35 if yaw > 0 else -35) if abs(yaw) > 35 else 0.0
    return True


def _fix_crowd(b):
    if b.get('followers'):
        for fd in b['followers']:
            fd['gap'] = round(fd.get('gap', 2.0) * 1.25, 2); fd['row'] = round(fd.get('row', 2.3) * 1.2, 2)
    life = b.get('life')
    if life is None:
        b['life'] = [3, 1]
    else:
        b['life'] = [max(0, int(life[0]) - 1), max(0, int(life[1]) - (1 if life[0] <= 1 else 0))]
    return True


def repair(clip, py, log=print, rounds=4, cwd=None):
    """Check, fix plan.json, check again. Returns the messages that are still left (logged, never sent)."""
    left = {}
    for r in range(rounds + 1):
        res = subprocess.run([py, 'make_video.py', 'check', os.path.basename(clip)], capture_output=True, text=True, cwd=cwd)
        probs = parse_check(res.stdout)
        left = probs
        if not probs or r == rounds:
            break
        pp = os.path.join(clip, 'plan.json')
        plan = json.load(open(pp, encoding='utf-8'))
        changed = False
        for i, msgs in probs.items():
            b = plan['beats'][i]
            done_overlap = False
            for m in msgs:
                mo = re.match(r'bodies overlap: (\S+) \+ (\S+) at [\d.]+s \(([\d.]+) studs\)', m)
                if mo:
                    if not done_overlap:               # one fix per beat per round, then look again
                        changed |= _fix_overlap(b, mo.group(1), mo.group(2), float(mo.group(3)))
                        done_overlap = True
                elif m.startswith('CLIP: ') and 'extras/crowd' in m:
                    changed |= _fix_crowd(b)
                elif re.search(r'BACK: (\S+) faces', m):
                    changed |= _fix_back(b, re.search(r'BACK: (\S+) faces', m).group(1))
                elif m.startswith('unknown set'):
                    b['set'] = 'baseplate'; changed = True
        log('repair round %d: %d beat(s) with problems, plan %s' % (r + 1, len(probs), 'changed' if changed else 'unchanged'))
        if not changed:
            break
        json.dump(plan, open(pp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return left
