"""Builds / installs the NEW characters and worlds (sets) a story brings along.

story.json may contain
  "new_characters": [ {name, like, skin, shirt, pants, hair, hat, face_hair ...}, ...]   (see make_character.py)
  "new_sets":       [ {name, py: "<python source of build(rng, lk)>", meta: {use, look, surface, stage, lanes, spots}}, ...]
prepare.py adds the characters of the Turkish catalog that the story uses, builds everything ONCE and stores the finished
characters in bounce/clips/job/new_avatars; every drawing machine then only copies them into place (install_all), so all
machines use exactly the same characters and nobody repeats the work."""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_character


def _write_sets(spec):
    lib = os.path.join(ROOT, 'bounce', 'render', 'setlib'); os.makedirs(lib, exist_ok=True); n = 0
    for s in spec.get('sets', []):
        name = s['name']
        meta = dict(use=name, look='room', surface='wood', ambience=None, stage=[-12, -3, 12, 5], lanes=[], spots=[]); meta.update(s.get('meta', {}))
        open(os.path.join(lib, name + '.py'), 'w', encoding='utf-8').write(s['py'])
        json.dump(meta, open(os.path.join(lib, name + '.json'), 'w'), ensure_ascii=False)
        n += 1
    return n


def build_all(path, copy_to=None):
    """Prepare job: build every character/set listed in custom.json; copy finished characters to copy_to."""
    if not os.path.exists(path):
        return 0
    spec = json.load(open(path, encoding='utf-8')); n = 0
    for c in spec.get('characters', []):
        make_character.build(c); n += 1
        if copy_to:
            os.makedirs(copy_to, exist_ok=True)
            shutil.copytree(os.path.join(make_character.AV, c['name']), os.path.join(copy_to, c['name']), dirs_exist_ok=True)
    return n + _write_sets(spec)


def install_all(clip):
    """Drawing / assemble jobs: put the finished characters and the sets of this story in place (fast, no rebuilding)."""
    n = 0
    src = os.path.join(clip, 'new_avatars')
    if os.path.isdir(src):
        for name in sorted(os.listdir(src)):
            shutil.copytree(os.path.join(src, name), os.path.join(make_character.AV, name), dirs_exist_ok=True); n += 1
    path = os.path.join(clip, 'custom.json')
    if os.path.exists(path):
        n += _write_sets(json.load(open(path, encoding='utf-8')))
    return n


if __name__ == '__main__':
    print('custom items built:', build_all(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'bounce', 'clips', 'job', 'custom.json')))
