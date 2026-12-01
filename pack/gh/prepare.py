"""Render job 1 (prepare). Turns what the bot received (story.json + the MP3, or the built-in demo) into a clip folder,
aligns the voice to the words, checks the staging and decides how to split the drawing over many machines.

Env: CHAT_ID STORY_FILE_ID AUDIO_FILE_ID QUALITY(test|draft|final) MODE(user|demo) [LOCAL_STORY LOCAL_AUDIO for tests]
Writes bounce/clips/job/{script.txt,plan.json,story.py,audio/,timings.json,gh_meta.json} and the matrix to $GITHUB_OUTPUT."""
import os, sys, re, json, glob, shutil, subprocess, importlib.util, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'bot')); os.chdir(ROOT)
import tg, messages as T

CHAT = os.environ.get('CHAT_ID', ''); MODE = os.environ.get('MODE', 'user'); QUALITY = os.environ.get('QUALITY', 'final')
PRESETS = {'test': dict(res='540x960', samples=8, quality=None, groups=4),
           'draft': dict(res='720x1280', samples=12, quality=None, groups=10),
           'final': dict(res='1080x1920', samples=24, quality='final', groups=20)}
P = dict(PRESETS.get(QUALITY, PRESETS['final']))
if os.environ.get('GH_RES'): P['res'] = os.environ['GH_RES']          # tests only
if os.environ.get('GH_SAMPLES'): P['samples'] = int(os.environ['GH_SAMPLES'])
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job')


def say(txt):
    print(txt, flush=True)
    if CHAT: tg.send(CHAT, txt, note=False)


def fail(txt):
    print('FAIL:', txt, flush=True)
    if CHAT: tg.send(CHAT, '❌ ' + txt, note=False)
    sys.exit(1)


def tg_download(file_id, dest_noext):
    info = tg.call('getFile', file_id=file_id)
    if not info: fail('Telegram dosyayı vermedi (süresi dolmuş olabilir). MP3 ve story dosyasını tekrar gönder.')
    ext = os.path.splitext(info['file_path'])[1] or '.bin'
    r = requests.get(f"{tg.FILE_API}/{info['file_path']}", timeout=180); r.raise_for_status()
    open(dest_noext + ext, 'wb').write(r.content)
    return dest_noext + ext


def main():
    shutil.rmtree(CLIP, ignore_errors=True); os.makedirs(os.path.join(CLIP, 'audio'))
    if not os.path.exists('settings.json'): shutil.copy('settings.example.json', 'settings.json')
    if MODE == 'demo':
        for f in ('script.txt', 'plan.json'): shutil.copy(os.path.join('examples', 'demo', f), os.path.join(CLIP, f))
        target = '15'
    else:
        src = os.environ.get('LOCAL_STORY') or tg_download(os.environ['STORY_FILE_ID'], '/tmp/story')
        try: plan = json.load(open(src, encoding='utf-8-sig'))
        except Exception as e: fail('story.json okunamadı: %s' % e)
        beats = plan.get('beats') or []
        if not beats or not all(isinstance(b, dict) and b.get('text') for b in beats): fail('story.json içinde sahne (beats) yok ya da bir sahnenin metni boş.')
        custom = dict(characters=plan.pop('new_characters', []) or [], sets=plan.pop('new_sets', []) or [])
        json.dump(custom, open(os.path.join(CLIP, 'custom.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        sys.path.insert(0, os.path.join(ROOT, 'gh')); import build_custom
        n_custom = build_custom.build_all(os.path.join(CLIP, 'custom.json'))
        if n_custom: print('built %d new character(s)/world(s)' % n_custom, flush=True)
        json.dump(plan, open(os.path.join(CLIP, 'plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(os.path.join(CLIP, 'script.txt'), 'w', encoding='utf-8').write(' '.join(re.sub(r'\s+', ' ', b['text']).strip() for b in beats))
        aud = os.environ.get('LOCAL_AUDIO') or tg_download(os.environ['AUDIO_FILE_ID'], '/tmp/vo_in')
        shutil.copy(aud, os.path.join(CLIP, 'audio', 'vo_raw' + os.path.splitext(aud)[1]))
        target = '3600'      # our own recording: never speed it up
    open(os.path.join(CLIP, 'story.py'), 'w').write(
        'import os\nimport sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))\n'
        'import plan_story  # noqa: E402\nFPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))\n')

    music = sorted(glob.glob(os.path.join('assets', 'music', '*.mp3')) + glob.glob(os.path.join('assets', 'music', '*.wav')))
    if music: shutil.copy(music[0], os.path.join(CLIP, 'audio', 'music' + os.path.splitext(music[0])[1]))   # the owner's background music

    py = sys.executable
    lang = 'en'
    try: lang = (json.load(open(os.path.join(CLIP, 'plan.json'), encoding='utf-8')).get('lang') or 'en')[:2].lower()
    except Exception: pass
    venv = dict(os.environ)
    if lang != 'en':           # the built-in aligner only understands English: use Whisper for other languages
        subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'faster-whisper'], check=True)
        venv.update(VO_ALIGN='whisper', VO_LANG=lang)
    r = subprocess.run([py, 'make_video.py', 'voice', 'job', '--target', target], capture_output=True, text=True, env=venv)
    print(r.stdout[-3000:], r.stderr[-3000:], flush=True)
    if r.returncode != 0: fail('Ses hazırlanamadı:\n' + (r.stderr or r.stdout)[-600:])
    m = re.search(r'words (\d+)\s+unaligned (\d+)', r.stdout)
    if m and int(m.group(1)) and int(m.group(2)) / int(m.group(1)) > 0.3:
        say('⚠️ Seslendirme ile senaryo metni pek uyuşmuyor (%s kelimenin %s tanesi seste bulunamadı). Video yine de üretilecek, altyazı kayabilir.' % m.groups())

    r = subprocess.run([py, 'make_video.py', 'check', 'job'], capture_output=True, text=True)
    print(r.stdout[-6000:], flush=True)
    probs = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith('- ')]
    if probs: say('⚠️ Sahneleme uyarıları (%d):\n' % len(probs) + '\n'.join(probs[:12]))

    spec = importlib.util.spec_from_file_location('story_job', os.path.join(CLIP, 'story.py'))
    st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
    frames = []
    for i, (name, t0, t1, set_name, fn) in enumerate(st.SEGMENTS):
        f0, f1 = st.frames_of(t0, t1); frames.append((i, f1 - f0))
    n = max(1, min(P['groups'], len(frames)))
    loads = [0] * n; groups = [[] for _ in range(n)]
    for i, fr in sorted(frames, key=lambda x: -x[1]):
        k = loads.index(min(loads)); groups[k].append(i); loads[k] += fr
    matrix = [dict(id=g, segs=','.join(str(i) for i in sorted(s))) for g, s in enumerate(groups) if s]
    tm = json.load(open(os.path.join(CLIP, 'timings.json')))
    total = sum(f for _, f in frames)
    meta = dict(res=P['res'], samples=P['samples'], quality=P['quality'], fps=st.FPS, segments=len(frames), frames=total, duration=tm['duration'], lang=lang)
    json.dump(meta, open(os.path.join(CLIP, 'gh_meta.json'), 'w'))
    for junk in ('audio/_tmp.wav',): 
        try: os.remove(os.path.join(CLIP, junk))
        except OSError: pass
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as f:
            f.write('matrix=' + json.dumps(matrix) + '\n'); f.write('res=%s\nsamples=%s\nquality=%s\n' % (P['res'], P['samples'], P['quality'] or ''))
    print('PLAN segments=%d frames=%d groups=%d duration=%.1fs' % (len(frames), total, len(matrix), tm['duration']))
    if CHAT: tg.send(CHAT, T.PLAN_READY.format(sec=int(tm['duration']), scenes=len(frames), frames=total, machines=len(matrix)), note=False)


if __name__ == '__main__': main()
