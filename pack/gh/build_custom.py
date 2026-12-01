"""Builds the NEW characters and worlds (sets) a story brings along.

story.json may contain
  "new_characters": [ {name, like, skin, shirt, pants, hair, hat, face_hair ...}, ...]   (see make_character.py)
  "new_sets":       [ {name, py: "<python source of build(rng, lk)>", meta: {use, look, surface, stage, lanes, spots}}, ...]
prepare.py stores them in bounce/clips/job/custom.json; every machine that draws calls this script first, so the
new characters and worlds exist wherever the video is drawn."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_character


def build_all(path):
    if not os.path.exists(path): return 0
    spec = json.load(open(path, encoding='utf-8')); n = 0
    for c in spec.get('characters', []):
        make_character.build(c); n += 1
    lib = os.path.join(ROOT, 'bounce', 'render', 'setlib'); os.makedirs(lib, exist_ok=True)
    for s in spec.get('sets', []):
        name = s['name']
        meta = dict(use=name, look='room', surface='wood', ambience=None, stage=[-12, -3, 12, 5], lanes=[], spots=[]); meta.update(s.get('meta', {}))
        open(os.path.join(lib, name + '.py'), 'w', encoding='utf-8').write(s['py'])
        json.dump(meta, open(os.path.join(lib, name + '.json'), 'w'), ensure_ascii=False)
        n += 1
    return n


if __name__ == '__main__':
    print('custom items built:', build_all(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'bounce', 'clips', 'job', 'custom.json')))
