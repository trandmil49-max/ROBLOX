"""Render job 3 (assemble). Rebuilds the frames of every segment from the stored chunks, then runs the engine's own
finishing steps (colour grade, one-word captions, sound effects + music mix) and delivers the video.

Env: CHAT_ID TELEGRAM_BOT_TOKEN GH_TOKEN GITHUB_REPOSITORY GITHUB_RUN_ID   (LOCAL=1 skips publishing/Telegram)"""
import os, sys, json, glob, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'bot'))
import tg, messages as T
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job'); SEGDL = os.path.join(ROOT, 'segdl')
CHAT = os.environ.get('CHAT_ID', ''); LOCAL = os.environ.get('LOCAL') == '1'
meta = json.load(open(os.path.join(CLIP, 'gh_meta.json')))

# 1. bring every segment back as numbered frames
n = 0
for d in sorted(glob.glob(os.path.join(SEGDL, '**', 'seg_*'), recursive=True)):
    i = int(os.path.basename(d).split('_')[1])
    fd = os.path.join(CLIP, 'segs', str(i), 'frames'); os.makedirs(fd, exist_ok=True)
    shutil.copy(os.path.join(d, 'bake.json'), os.path.join(CLIP, 'segs', str(i), 'bake.json'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(d, 'frames.mp4'), '-start_number', '1', os.path.join(fd, '%04d.png')], check=True)
    n += 1
print('segments restored:', n, 'of', meta['segments'], flush=True)
if n != meta['segments']: sys.exit('only %d of %d segments arrived' % (n, meta['segments']))

# 2. grade + captions + audio mix + encode (the engine's own post steps)
# the owner's sound rules: voice 80 %, music 20 %, no sound effects, no ambience
os.environ.update(NO_SFX='1', MIX_VOICE='0.8', MIX_MUSIC='0.2', CAPTION_LANG=meta.get('lang', 'en'))
cmd = [sys.executable, 'bounce/tools/story_render.py', CLIP, '--only-post', '--res', meta['res'], '--samples', str(meta['samples'])]
if meta.get('quality'): cmd += ['--quality', meta['quality']]
if subprocess.run(cmd).returncode != 0: sys.exit('finishing steps failed')
out = os.path.join(CLIP, 'out.mp4')
if not os.path.exists(out): sys.exit('no out.mp4 produced')
os.makedirs('final', exist_ok=True); shutil.copy(out, 'final/video.mp4')
size_mb = os.path.getsize(out) / 1048576
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip() or 0)
json.dump(dict(duration=dur, size_mb=round(size_mb, 1)), open('final/info.json', 'w'))
print('VIDEO', round(size_mb, 1), 'MB', round(dur, 1), 's')
