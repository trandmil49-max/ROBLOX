"""Renders one chunk of one shard: Blender frames -> finished frames -> mini video. Usage:
   python3 engine/run_shard.py --plan plan.json --work work --index 3 --chunk 2 --chunks 5"""
import os, sys, json, subprocess, argparse, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True); ap.add_argument('--work', required=True); ap.add_argument('--index', type=int, required=True)
    ap.add_argument('--chunk', type=int, default=0); ap.add_argument('--chunks', type=int, default=1); ap.add_argument('--faces')
    a = ap.parse_args()
    a.plan = os.path.abspath(a.plan); a.work = os.path.abspath(a.work)
    plan = json.load(open(a.plan)); f0, f1 = plan['shards'][a.index] if a.index < len(plan['shards']) else (0, 0)
    n = f1 - f0
    c0 = f0 + n * a.chunk // a.chunks; c1 = f0 + n * (a.chunk + 1) // a.chunks
    if c1 <= c0: print('empty chunk'); return
    fr = os.path.join(a.work, f'frames_{a.index}_{a.chunk}'); os.makedirs(fr, exist_ok=True)
    if a.faces and os.path.isdir(a.faces): shutil.copytree(os.path.abspath(a.faces), os.path.join(fr, '_faces'), dirs_exist_ok=True)
    blender = os.environ.get('BLENDER', 'blender')
    engine = os.environ.get('RBX_ENGINE', 'eevee').lower()
    cmd = [blender, '-b', '--factory-startup', '-P', os.path.join(HERE, 'render_shard.py'), '--', a.plan, str(c0), str(c1), fr]
    if engine != 'cycles' and shutil.which('xvfb-run'): cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24'] + cmd
    logdir = os.path.join(a.work, 'logs'); os.makedirs(logdir, exist_ok=True)
    log = os.path.join(logdir, f'blender_{a.index:03d}_{a.chunk}.log')
    print('RUN', ' '.join(cmd), '| engine =', engine, flush=True)
    with open(log, 'w') as lf:
        r = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
    text = open(log, errors='replace').read()
    for line in text.splitlines():
        if line.startswith(('SHOT', 'SHARD_DONE', 'SHOT_FAILED', 'Traceback')) or 'Error' in line: print(line)
    found = len(glob.glob(os.path.join(fr, 'f_*.png')))
    expected = n_expected(c0, c1, engine)
    print(f'blender exit={r.returncode} frames found={found} expected~{expected}', flush=True)
    if found == 0 or found < 0.9 * expected:
        tail = '\n'.join([l for l in text.splitlines() if l.strip()][-25:])
        print('::error::Blender did not produce the frames. Last log lines:\n' + tail)
        if a.index < 2 and a.chunk == 0:
            try:
                subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), 'bot', 'notify.py'), 'error', f'Blender kare üretemedi (parça {a.index}, motor: {engine}).\n' + tail[-1500:]], timeout=60)
            except Exception as e: print('notify failed', e)
        sys.exit(2)
    os.makedirs(os.path.join(a.work, 'parts'), exist_ok=True)
    out = os.path.join(a.work, 'parts', f'mini_{a.index:03d}_{a.chunk:02d}.mp4')
    subprocess.run([sys.executable, os.path.join(HERE, 'post.py'), a.plan, str(c0), str(c1), fr, out], check=True, env=dict(os.environ))
    shutil.rmtree(fr, ignore_errors=True)

def n_expected(c0, c1, engine):
    return max(1, (c1 - c0) // (2 if engine == 'cycles' else 1))

if __name__ == '__main__': main()
