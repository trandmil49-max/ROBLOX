"""Turkish character catalog: the names a story uses -> small recipes (characters_tr.json) -> built characters.
Only the characters a story really uses (plus its crowd) are built, so the repo stays small."""
import hashlib, json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(HERE, 'characters_tr.json')


def load():
    try:
        return json.load(open(CAT, encoding='utf-8'))
    except Exception:
        return {}


def used_avatars(plan):
    """Every avatar name a plan can draw: cast values, people placed/acting in a beat, crowd leaders and pools."""
    cast = plan.get('cast') or {}
    names = set(v for v in cast.values() if isinstance(v, str))
    for b in plan.get('beats', []):
        who = set(b.get('place', {}) or {}) | {d['who'] for d in (b.get('do') or []) if isinstance(d, dict) and 'who' in d}
        for w in who:
            names.add(cast.get(w, w))
        for fd in (b.get('followers') or []):
            names.add(cast.get(fd.get('leader'), fd.get('leader')))
            names.update(a for a in (fd.get('avatars') or []) if isinstance(a, str))
    names.update(a for a in (plan.get('extras') or []) if isinstance(a, str))
    return {n for n in names if isinstance(n, str)}


def _rng(plan):
    seed = hashlib.md5((plan['beats'][0].get('text', '') if plan.get('beats') else '').encode('utf-8')).hexdigest()
    return random.Random(int(seed[:10], 16))


def pick_crowd(cat, plan, n_extras=16, n_followers=8):
    """A Turkish-looking crowd: children, young people, parents, elders (scarves!) and shopkeepers, chosen per story."""
    r = _rng(plan)
    by = {}
    for k, v in cat.items():
        by.setdefault(v.get('kind', ''), []).append(k)
    for k in by:
        by[k].sort()
    order = [('erkek', 3), ('kız', 3), ('genç', 4), ('babalar', 2), ('anneler', 3), ('amcalar', 2), ('teyzeler', 3), ('dedeler', 2), ('nineler', 2), ('meslekler:', 4)]

    def from_kinds(prefix, n):
        pool = [k for kind, names in by.items() if kind.startswith(prefix) for k in names]
        return r.sample(pool, min(n, len(pool))) if pool else []
    crowd = []
    for prefix, n in order:
        crowd += from_kinds(prefix, n)
    crowd = list(dict.fromkeys(crowd))
    r.shuffle(crowd)
    return crowd[:n_extras], crowd[n_extras:n_extras + n_followers] or crowd[:n_followers]


def specs_for(names, cat):
    return [cat[n]['spec'] for n in sorted(names) if n in cat]
