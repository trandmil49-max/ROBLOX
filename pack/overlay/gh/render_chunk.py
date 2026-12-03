"""Render job 2 (one machine of many). Draws one ~5 second chunk (a few whole segments) with Blender, then stores every
segment as a near-lossless video + its bake.json (small files instead of thousands of PNGs).

    python gh/render_chunk.py "<segs e.g. 3,4>" <chunk_id>          env: BLENDER (set by the workflow)

A segment that fails is drawn again (up to 4 times, alone, with a fresh Blender); the job only fails when a segment still
cannot be drawn after that - and the workflow then re-runs the job by itself."""
import os, sys, json, glob, shutil, subprocess, time, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job')
OUT = os.path.join(ROOT, 'seg_out'); os.makedirs(OUT, exist_ok=True)
segs = [int(x) for x in sys.argv[1].split(',')]; cid = sys.argv[2]
meta = json.load(open(os.path.join(CLIP, 'gh_meta.json')))
env = dict(os.environ, LIBGL_ALWAYS_SOFTWARE='1')
sys.path.insert(0, os.path.join(ROOT, 'gh')); import build_custom
print('installed %d new character(s)/world(s)' % build_custom.install_all(CLIP), flush=True)

sys.path.insert(0, os.path.join(ROOT, 'bounce', 'tools'))
spec = importlib.util.spec_from_file_location('story_job', os.path.join(CLIP, 'story.py'))
st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)


def expected(s):
    name, t0, t1, set_name, fn = st.SEGMENTS[s]
    f0, f1 = st.frames_of(t0, t1)
    return f1 - f0


def frames_ok(s):
    return len(glob.glob(os.path.join(CLIP, 'segs', str(s), 'frames', '*.png'))) == expected(s)


def draw(todo):
    cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24', sys.executable, 'bounce/tools/story_render.py', CLIP,
           '--res', meta['res'], '--samples', str(meta['samples']), '--segs', ','.join(str(s) for s in todo), '--jobs', '1', '--render-only']
    if meta.get('quality'): cmd += ['--quality', meta['quality']]
    print('RUN', ' '.join(cmd), flush=True)
    t = time.time()
    r = subprocess.run(cmd, env=env)
    print('story_render exit %s after %.0fs' % (r.returncode, time.time() - t), flush=True)


def store(s):
    d = os.path.join(OUT, 'seg_%03d' % s); os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(CLIP, 'segs', str(s), 'bake.json'), os.path.join(d, 'bake.json'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(meta['fps']), '-i', os.path.join(CLIP, 'segs', str(s), 'frames', '%04d.png'),
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', os.path.join(d, 'frames.mp4')], check=True)
    print('segment', s, 'stored,', expected(s), 'frames', flush=True)


pending = list(segs)
for attempt in range(1, 5):
    if not pending: break
    for s in pending:                                           # a half-drawn segment is wiped before a new try
        shutil.rmtree(os.path.join(CLIP, 'segs', str(s)), ignore_errors=True)
    if attempt == 1:
        draw(pending)                                           # the whole chunk in one go (one Blender start per segment)
    else:
        for s in pending: draw([s])                             # then one segment at a time
    done = [s for s in pending if frames_ok(s) and os.path.exists(os.path.join(CLIP, 'segs', str(s), 'bake.json'))]
    for s in done: store(s)
    pending = [s for s in pending if s not in done]
    if pending:
        print('attempt %d: segments still missing: %s' % (attempt, pending), flush=True); time.sleep(10)
if pending:
    sys.exit('could not draw segment(s) %s of chunk %s after 4 tries' % (pending, cid))
print('chunk', cid, 'done')
