"""Render job 3 (assemble). Rebuilds the frames of every segment from the stored chunks, then runs the engine's own
finishing steps (colour grade, one-word captions, music mix) and prepares the video for delivery.

Env: CHAT_ID TELEGRAM_BOT_TOKEN GH_TOKEN GITHUB_REPOSITORY GITHUB_RUN_ID   (LOCAL=1 skips publishing/Telegram)"""
import os, sys, json, glob, shutil, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'bot')); sys.path.insert(0, os.path.join(ROOT, 'gh'))
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job'); SEGDL = os.path.join(ROOT, 'segdl')
meta = json.load(open(os.path.join(CLIP, 'gh_meta.json')))
FINAL = meta.get('final_res', '1080x1920'); fw, fh = [int(x) for x in FINAL.split('x')]

import build_custom
build_custom.install_all(CLIP)

# 1. bring every segment back as numbered frames (and bring cheaper renders up to the final size)
n = 0
for d in sorted(glob.glob(os.path.join(SEGDL, '**', 'seg_*'), recursive=True)):
    i = int(os.path.basename(d).split('_')[1])
    fd = os.path.join(CLIP, 'segs', str(i), 'frames'); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd, exist_ok=True)
    shutil.copy(os.path.join(d, 'bake.json'), os.path.join(CLIP, 'segs', str(i), 'bake.json'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(d, 'frames.mp4'), '-start_number', '1', os.path.join(fd, '%04d.png')], check=True)
    if meta.get('res') != FINAL:
        import cv2
        for p in sorted(glob.glob(os.path.join(fd, '*.png'))):
            im = cv2.imread(p, cv2.IMREAD_COLOR)
            if im is not None and (im.shape[1], im.shape[0]) != (fw, fh):
                cv2.imwrite(p, cv2.resize(im, (fw, fh), interpolation=cv2.INTER_LANCZOS4))
    n += 1
print('segments restored:', n, 'of', meta['segments'], flush=True)
if n != meta['segments']: sys.exit('only %d of %d segments arrived' % (n, meta['segments']))

# 2. grade + captions + audio mix + encode (the engine's own post steps)
# the owner's sound rules: voice 80 %, music 20 %, no sound effects, no ambience
# music only when the story wants it (Bu kasabada / In this town); Gorilla Dad has none: MIX_MUSIC=0 silences the bed
os.environ.update(NO_SFX='1', MIX_VOICE='0.8', MIX_MUSIC='0.2' if meta.get('music') else '0', CAPTION_LANG=meta.get('lang', 'en'))
cmd = [sys.executable, 'bounce/tools/story_render.py', CLIP, '--only-post', '--res', FINAL, '--samples', str(meta['samples'])]
if meta.get('quality'): cmd += ['--quality', meta['quality']]
if subprocess.run(cmd).returncode != 0: sys.exit('finishing steps failed')
out = os.path.join(CLIP, 'out.mp4')
if not os.path.exists(out): sys.exit('no out.mp4 produced')
os.makedirs('final', exist_ok=True); shutil.copy(out, 'final/video.mp4')
size_mb = os.path.getsize(out) / 1048576
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip() or 0)
took = max(1, int((time.time() - float(meta.get('t_start', time.time()))) / 60))

# the copy that goes to Telegram (bots may upload up to 50 MB): the original when it already fits, else the same video
# re-encoded at the highest bitrate that fits (flat Roblox colours compress very well)
TG_LIMIT_MB = 46.0
tg_file = 'video.mp4'
if size_mb > TG_LIMIT_MB and dur > 0:
    kbps = int((TG_LIMIT_MB * 8192) / dur - 130)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', 'final/video.mp4', '-c:v', 'libx264', '-preset', 'medium', '-b:v', '%dk' % kbps, '-maxrate', '%dk' % int(kbps * 1.4),
           '-bufsize', '%dk' % (kbps * 2), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', 'final/telegram.mp4']
    if subprocess.run(cmd).returncode == 0 and os.path.exists('final/telegram.mp4'): tg_file = 'telegram.mp4'
    print('telegram copy: %d kbps -> %.1f MB' % (kbps, os.path.getsize('final/' + tg_file) / 1048576), flush=True)
json.dump(dict(duration=dur, size_mb=round(size_mb, 1), took_min=took, res=FINAL, tg_file=tg_file, title=meta.get('title', ''), hashtags=meta.get('hashtags', '')), open('final/info.json', 'w'))
print('VIDEO', round(size_mb, 1), 'MB', round(dur, 1), 's', took, 'min')
