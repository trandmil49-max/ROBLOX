"""Checks which Blender render engine works on this machine and writes work/selftest/engine.txt  (eevee | cycles | none).
Run:  python3 engine/selftest.py --out work/selftest"""
import os, sys, subprocess, argparse, shutil, textwrap
HERE = os.path.dirname(os.path.abspath(__file__))

SCENE = textwrap.dedent('''
    import sys, os, random
    sys.path.insert(0, %r)
    import bpy
    from rbx.core import *; from rbx import stage, locations
    from rbx.character import Character
    sc = reset_scene(); stage.setup_render(sc, 270, 480, 30, samples=6); stage.build_world(sc, 'day')
    locations.street(sc, 'day', random.Random(1))
    cam, tgt = stage.make_camera(sc, 270, 480)
    ch = Character('T', dict(body='teen', skin='peach', hair='spiky', hair_color='black', top='green', outfit='jacket', top2='yellow', bottom='jeans'), %r)
    ch.place(0, 0, 0.1); ch.set_expression_timeline([(1, 'happy')], 30); ch.animate('idle', 1, 2, 30)
    stage.setup_shot_camera(cam, tgt, 'medium', (0, 0), (0, 0), 1, 2, 30, random.Random(2), 'static', side=8)
    sc.frame_set(1); sc.render.filepath = %r
    bpy.ops.render.render(write_still=True)
    print('SELFTEST_RENDER_OK')
''')

def brightness(png):
    try:
        from PIL import Image, ImageStat
        im = Image.open(png).convert('L'); st = ImageStat.Stat(im)
        return st.mean[0], st.stddev[0]
    except Exception as e:
        return None, None

def try_engine(name, out):
    png = os.path.join(out, f'selftest_{name}.png'); log = os.path.join(out, f'selftest_{name}.log')
    faces = os.path.join(out, 'faces'); os.makedirs(faces, exist_ok=True)
    sys.path.insert(0, HERE)
    from faces_gen import ensure_face
    ensure_face(faces, 'happy')
    scene = os.path.join(out, f'scene_{name}.py'); open(scene, 'w').write(SCENE % (HERE, faces, png))
    env = dict(os.environ); env['RBX_ENGINE'] = name
    blender = os.environ.get('BLENDER', 'blender')
    cmd = [blender, '-b', '--factory-startup', '-P', scene]
    if name == 'eevee' and shutil.which('xvfb-run'): cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24'] + cmd
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, env=env)
        txt = (r.stdout or '') + '\n' + (r.stderr or '')
    except Exception as e:
        txt = f'exception: {e!r}'
    open(log, 'w').write(txt)
    ok = os.path.exists(png) and 'SELFTEST_RENDER_OK' in txt
    mean, std = brightness(png) if ok else (None, None)
    if ok and (mean is None or mean < 8 or (std is not None and std < 3)): ok = False; txt += f'\\nimage looks empty/black (mean={mean}, std={std})'
    print(f'[selftest] {name}: ok={ok} mean={mean} std={std}')
    return ok, txt

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='work/selftest'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    chosen = 'none'; tails = []
    for name in ('eevee', 'cycles'):
        ok, txt = try_engine(name, a.out)
        if ok: chosen = name; break
        tails.append(f'--- {name} failed ---\n' + '\n'.join([l for l in txt.splitlines() if l.strip()][-14:]))
    open(os.path.join(a.out, 'engine.txt'), 'w').write(chosen)
    open(os.path.join(a.out, 'failure_tail.txt'), 'w').write('\n'.join(tails))
    print('[selftest] chosen engine:', chosen)
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho: open(gho, 'a').write(f'engine={chosen}\n')
    sys.exit(0 if chosen != 'none' else 1)

if __name__ == '__main__': main()
