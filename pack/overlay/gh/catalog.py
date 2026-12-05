"""English character catalog: the names a story uses -> small recipes (characters_en.json) -> built characters.
Two pools: 'town' (In this town stories) and 'gorilla' (Gorilla Dad stories). Only the characters a story really uses
(plus its crowd) are built, so the repo stays small."""
import hashlib, json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(HERE, 'characters_en.json')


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


def pool_of(cat, plan):
    """'gorilla' when the story casts a Gorilla Dad family member, else 'town'."""
    for v in (plan.get('cast') or {}).values():
        if isinstance(v, str) and cat.get(v, {}).get('pool') == 'gorilla': return 'gorilla'
    return 'town'


def pick_crowd(cat, plan, n_extras=16, n_followers=8):
    """Background people from the same pool as the story's cast (never the cast itself), chosen per story."""
    r = _rng(plan)
    pool = pool_of(cat, plan)
    cast = set(v for v in (plan.get('cast') or {}).values() if isinstance(v, str))
    names = sorted(k for k, v in cat.items() if v.get('pool') == pool and k not in cast)
    r.shuffle(names)
    return names[:n_extras], (names[n_extras:n_extras + n_followers] or names[:n_followers])


def specs_for(names, cat):
    return [cat[n]['spec'] for n in sorted(names) if n in cat]
