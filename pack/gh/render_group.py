"""Render job 2 (one machine of many). Draws the given segments with Blender, then stores every segment as a
near-lossless video chunk + its bake.json (small files instead of thousands of PNGs).

    python gh/render_group.py "<segs e.g. 3,7,12>" <group_id>          env: BLENDER, XVFB (set by the workflow)"""
import os, sys, json, glob, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job')
OUT = os.path.join(ROOT, 'seg_out'); os.makedirs(OUT, exist_ok=True)
segs = sys.argv[1]; gid = sys.argv[2]
meta = json.load(open(os.path.join(CLIP, 'gh_meta.json')))
env = dict(os.environ, LIBGL_ALWAYS_SOFTWARE='1')
sys.path.insert(0, os.path.join(ROOT, 'gh')); import build_custom
build_custom.build_all(os.path.join(CLIP, 'custom.json'))     # new characters / worlds of this story

cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24', sys.executable, 'bounce/tools/story_render.py', CLIP,
       '--res', meta['res'], '--samples', str(meta['samples']), '--segs', segs, '--jobs', '1', '--render-only']
if meta.get('quality'): cmd += ['--quality', meta['quality']]
print('RUN', ' '.join(cmd), flush=True)
r = subprocess.run(cmd, env=env)
if r.returncode != 0: sys.exit('drawing failed on this machine (group %s)' % gid)

# expected frame counts come from the story itself
import importlib.util
sys.path.insert(0, os.path.join(ROOT, 'bounce', 'tools'))
spec = importlib.util.spec_from_file_location('story_job', os.path.join(CLIP, 'story.py'))
st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
for s in [int(x) for x in segs.split(',')]:
    name, t0, t1, set_name, fn = st.SEGMENTS[s]
    f0, f1 = st.frames_of(t0, t1)
    frames = sorted(glob.glob(os.path.join(CLIP, 'segs', str(s), 'frames', '*.png')))
    if len(frames) != f1 - f0: sys.exit('segment %d drew %d frames, expected %d' % (s, len(frames), f1 - f0))
    d = os.path.join(OUT, 'seg_%03d' % s); os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(CLIP, 'segs', str(s), 'bake.json'), os.path.join(d, 'bake.json'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(meta['fps']), '-i', os.path.join(CLIP, 'segs', str(s), 'frames', '%04d.png'),
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', os.path.join(d, 'frames.mp4')], check=True)
    print('segment', s, 'stored,', len(frames), 'frames', flush=True)
