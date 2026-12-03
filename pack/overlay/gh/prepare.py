"""Render job 1 (prepare). Turns what the bot received (story.json + the MP3, or the built-in demo) into a clip folder,
fixes the staging by itself, aligns the voice to the words and splits the drawing into ~5 second chunks.

Env: CHAT_ID STORY_FILE_ID AUDIO_FILE_ID QUALITY(test|draft|final) MODE(user|demo) [LOCAL_STORY LOCAL_AUDIO for tests]
Writes bounce/clips/job/{script.txt,plan.json,story.py,audio/,timings.json,gh_meta.json,new_avatars/} and the matrix to
$GITHUB_OUTPUT.  The owner never receives staging warnings: they are repaired here and only logged (repair_log.txt)."""
import os, sys, re, json, glob, shutil, subprocess, importlib.util, time, math, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'bot')); sys.path.insert(0, os.path.join(ROOT, 'gh')); sys.path.insert(0, os.path.join(ROOT, 'bounce', 'core'))
os.chdir(ROOT)
import tg, messages as T
import plan_fix, catalog, build_custom

T_START = time.time()
CHAT = os.environ.get('CHAT_ID', ''); MODE = os.environ.get('MODE', 'user'); QUALITY = os.environ.get('QUALITY', 'final')
CHUNK_FRAMES = 120                     # about 5 seconds at 24 fps
# quality ladder: the first rung that fits the time target is used (rung 0 = full quality)
LADDER = [dict(res='1080x1920', samples=24, quality='final', cost=1.0),
          dict(res='1080x1920', samples=14, quality='final', cost=0.62),
          dict(res='1080x1920', samples=8, quality='final', cost=0.42),
          dict(res='720x1280', samples=12, quality='final', cost=0.24),
          dict(res='720x1280', samples=8, quality=None, cost=0.13)]
FAST = {'test': dict(res='540x960', samples=8, quality=None), 'draft': dict(res='720x1280', samples=12, quality=None)}
TARGET_MIN = float(os.environ.get('GH_TARGET_MIN', '100'))     # wanted wall-clock minutes for the drawing
CLIP = os.path.join(ROOT, 'bounce', 'clips', 'job')
LOG = []


def log(msg):
    print(msg, flush=True); LOG.append(msg)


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
    for i in range(4):
        try:
            r = requests.get(f"{tg.FILE_API}/{info['file_path']}", timeout=180); r.raise_for_status()
            open(dest_noext + ext, 'wb').write(r.content)
            return dest_noext + ext
        except Exception as e:
            print('download retry', i, e, flush=True); time.sleep(5)
    fail('Dosya indirilemedi. MP3 ve story dosyasını tekrar gönder.')


def load_story_module():
    spec = importlib.util.spec_from_file_location('story_job', os.path.join(CLIP, 'story.py'))
    st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
    return st


def known_sets():
    import setinfo
    names = set(setinfo.SETS)
    for f in glob.glob(os.path.join(ROOT, 'bounce', 'render', 'setlib', '*.json')):
        names.add(os.path.splitext(os.path.basename(f))[0])
    return names


def stage_story(plan, custom):
    """Everything we add to a story before drawing (all of it optional: any failure leaves the story as written)."""
    import setinfo
    plan_fix.normalize(plan, known_sets=known_sets(), log=log)
    cat = catalog.load()
    have = set(os.listdir(os.path.join(ROOT, 'assets', 'avatars_classic'))) if os.path.isdir(os.path.join(ROOT, 'assets', 'avatars_classic')) else set()
    own = {c.get('name') for c in custom['characters']}
    if cat and not plan.get('extras'):
        extras, followers = catalog.pick_crowd(cat, plan)
        plan['extras'] = extras
    else:
        followers = []
    added = plan_fix.add_intro(plan, setinfo, log=log) if plan.get('intro', True) is not False else False
    if added and followers:
        for fd in plan['beats'][0].get('followers', []):
            fd.setdefault('avatars', followers)
    need = {a for a in catalog.used_avatars(plan) if a in cat and a not in have and a not in own}
    custom['characters'] += catalog.specs_for(need, cat)
    log('catalog characters used: %d' % len(need))
    return plan


def make_matrix(st, frames):
    total = sum(f for _, f in frames)
    target = max(CHUNK_FRAMES, -(-total // 240))                 # never more than 240 chunks (GitHub allows 256 per matrix)
    chunks, cur, n = [], [], 0
    for i, f in frames:
        cur.append(i); n += f
        if n >= target:
            chunks.append((cur, n)); cur, n = [], 0
    if cur:
        if chunks and n < target * 0.4: chunks[-1] = (chunks[-1][0] + cur, chunks[-1][1] + n)
        else: chunks.append((cur, n))
    matrix = []
    for k, (segs, nf) in enumerate(chunks):
        t0 = st.SEGMENTS[segs[0]][1]; t1 = st.SEGMENTS[segs[-1]][2]
        matrix.append(dict(id='c%03d' % k, label='%d-%d sn' % (int(round(t0)), int(round(t1))), segs=','.join(str(i) for i in segs), frames=nf))
    return matrix


def probe(st, frames, py):
    """Seconds per frame (f) and per Blender start-up (o) at full quality, measured on the middle of the video. None if it cannot."""
    if not os.environ.get('BLENDER') or os.environ.get('GH_NO_PROBE'):
        return None
    try:
        long_ = [i for i, f in frames if f >= 6]
        if not long_: return None
        seg = long_[len(long_) // 2]
        base = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24', py, os.path.join('bounce', 'run.py'), os.path.join(CLIP, 'story.py'),
                '--fps', str(st.FPS), '--res', LADDER[0]['res'], '--samples', str(LADDER[0]['samples']), '--sheet-only', '--quality', 'final']
        env = dict(os.environ, SEG=str(seg), LIBGL_ALWAYS_SOFTWARE='1')

        def one(fr):
            out = '/tmp/probe_out'; shutil.rmtree(out, ignore_errors=True)
            t = time.time()
            r = subprocess.run(base + ['--out', out, '--frames', fr], env=env, capture_output=True, text=True, timeout=1500)
            if 'done ->' not in r.stdout:
                log('probe failed: ' + (r.stdout + r.stderr)[-600:]); return None
            return time.time() - t
        a = one('1-1'); b = one('1-3')
        if a is None or b is None: return None
        f = max(0.5, (b - a) / 2.0); o = max(0.0, a - f)
        log('probe: %.1fs per frame, %.1fs per start (full quality)' % (f, o))
        return f, o
    except Exception as e:
        log('probe skipped: %r' % e); return None


def choose_quality(st, frames, matrix, py):
    """Picks the best rung of the ladder that finishes within the time target. Returns (preset, eta_minutes)."""
    if QUALITY in FAST: return dict(FAST[QUALITY], cost=1.0), None
    pr = probe(st, frames, py)
    if pr is None: return dict(LADDER[0]), None
    f, o = pr
    waves = math.ceil(len(matrix) / 19.0)
    avg_seg = sum(len(m['segs'].split(',')) for m in matrix) / max(1, len(matrix)); avg_fr = sum(m['frames'] for m in matrix) / max(1, len(matrix))
    best, eta = LADDER[-1], None
    for rung in LADDER:
        chunk_s = avg_seg * o * (0.6 + 0.4 * rung['cost']) + avg_fr * f * rung['cost'] + 240       # +4 min machine set-up
        est = (waves * chunk_s + 600) / 60.0
        best, eta = rung, est
        if est <= TARGET_MIN: break
    log('chosen quality: %s samples %s (estimated %.0f min, target %.0f)' % (best['res'], best['samples'], eta, TARGET_MIN))
    return dict(best), eta


def main():
    shutil.rmtree(CLIP, ignore_errors=True); os.makedirs(os.path.join(CLIP, 'audio'))
    if not os.path.exists('settings.json'): shutil.copy('settings.example.json', 'settings.json')
    custom = dict(characters=[], sets=[])
    if MODE == 'demo':
        for f in ('script.txt', 'plan.json'): shutil.copy(os.path.join('examples', 'demo', f), os.path.join(CLIP, f))
        target = '15'; plan = json.load(open(os.path.join(CLIP, 'plan.json'), encoding='utf-8'))
    else:
        src = os.environ.get('LOCAL_STORY') or tg_download(os.environ['STORY_FILE_ID'], '/tmp/story')
        try: plan = json.load(open(src, encoding='utf-8-sig'))
        except Exception as e: fail('story.json okunamadı: %s' % e)
        beats = plan.get('beats') or []
        if not beats or not all(isinstance(b, dict) and b.get('text') for b in beats): fail('story.json içinde sahne (beats) yok ya da bir sahnenin metni boş.')
        custom = dict(characters=plan.pop('new_characters', []) or [], sets=plan.pop('new_sets', []) or [])
        aud = os.environ.get('LOCAL_AUDIO') or tg_download(os.environ['AUDIO_FILE_ID'], '/tmp/vo_in')
        shutil.copy(aud, os.path.join(CLIP, 'audio', 'vo_raw' + os.path.splitext(aud)[1]))
        target = '3600'      # our own recording: never speed it up
    original = json.loads(json.dumps(plan)); original_custom = json.loads(json.dumps(custom))
    try:
        if custom['sets']: build_custom._write_sets(custom)
        plan = stage_story(plan, custom)
    except Exception as e:
        log('story staging skipped (%r): the story is drawn as written' % e)
        plan, custom = original, original_custom
        plan = plan_fix.normalize(plan, log=log)
    json.dump(custom, open(os.path.join(CLIP, 'custom.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    try:
        n_custom = build_custom.build_all(os.path.join(CLIP, 'custom.json'), copy_to=os.path.join(CLIP, 'new_avatars'))
        print('built %d new character(s)/world(s)' % n_custom, flush=True)
    except Exception as e:
        log('building the story\'s own characters failed: %r' % e)
        if MODE != 'demo': fail('Karakterler hazırlanamadı: %s' % str(e)[:300])
    json.dump(plan, open(os.path.join(CLIP, 'plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(CLIP, 'script.txt'), 'w', encoding='utf-8').write(' '.join(re.sub(r'\s+', ' ', b['text']).strip() for b in plan['beats']))
    open(os.path.join(CLIP, 'story.py'), 'w').write(
        'import os\nimport sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))\n'
        'import plan_story  # noqa: E402\nFPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))\n')

    music = sorted(glob.glob(os.path.join('assets', 'music', '*.mp3')) + glob.glob(os.path.join('assets', 'music', '*.wav')))
    if music: shutil.copy(music[0], os.path.join(CLIP, 'audio', 'music' + os.path.splitext(music[0])[1]))   # the owner's background music, every video

    py = sys.executable
    lang = (plan.get('lang') or 'en')[:2].lower()
    venv = dict(os.environ)
    if lang != 'en':           # the built-in aligner only understands English: use Whisper for other languages
        subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'faster-whisper'], check=True)
        venv.update(VO_ALIGN='whisper', VO_LANG=lang)
    r = None
    for attempt in range(3):
        r = subprocess.run([py, 'make_video.py', 'voice', 'job', '--target', target], capture_output=True, text=True, env=venv)
        print(r.stdout[-3000:], r.stderr[-3000:], flush=True)
        if r.returncode == 0: break
        time.sleep(15)       # model download / network hiccups
    if r.returncode != 0: fail('Ses hazırlanamadı:\n' + (r.stderr or r.stdout)[-600:])
    m = re.search(r'words (\d+)\s+unaligned (\d+)', r.stdout)
    if m and int(m.group(1)) and int(m.group(2)) / int(m.group(1)) > 0.3:
        say('⚠️ Seslendirme ile senaryo metni pek uyuşmuyor (%s kelimenin %s tanesi seste bulunamadı). Video yine de üretilecek, altyazı kayabilir.' % m.groups())

    # --- the staging is repaired here, silently (camera problems are solved inside the engine's plan_story.py)
    try:
        left = plan_fix.repair(CLIP, py, log=log, cwd=ROOT)
        for i, msgs in left.items():
            for msg in msgs: log('left over (beat %d): %s' % (i, msg))
    except Exception as e:
        log('repair skipped: %r' % e)

    try:
        st = load_story_module()
    except Exception as e:                                       # a repair or the intro broke the story: draw it as written
        log('story did not load after the changes (%r): back to the original' % e)
        json.dump(original, open(os.path.join(CLIP, 'plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        st = load_story_module()
    frames = []
    for i, (name, t0, t1, set_name, fn) in enumerate(st.SEGMENTS):
        f0, f1 = st.frames_of(t0, t1); frames.append((i, f1 - f0))
    matrix = make_matrix(st, frames)
    P, eta = choose_quality(st, frames, matrix, py)
    tm = json.load(open(os.path.join(CLIP, 'timings.json')))
    total = sum(f for _, f in frames)
    meta = dict(res=P['res'], samples=P['samples'], quality=P['quality'], fps=st.FPS, segments=len(frames), frames=total, duration=tm['duration'],
                lang=lang, t_start=T_START, chunks=len(matrix), final_res='1080x1920')
    json.dump(meta, open(os.path.join(CLIP, 'gh_meta.json'), 'w'))
    open(os.path.join(CLIP, 'repair_log.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
    for junk in ('audio/_tmp.wav',):
        try: os.remove(os.path.join(CLIP, junk))
        except OSError: pass
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as f:
            f.write('matrix=' + json.dumps(matrix) + '\n'); f.write('res=%s\nsamples=%s\nquality=%s\n' % (P['res'], P['samples'], P['quality'] or ''))
    print('PLAN segments=%d frames=%d chunks=%d duration=%.1fs' % (len(frames), total, len(matrix), tm['duration']))
    if CHAT:
        eta_txt = ('\n⌛ Tahmini süre: ~%d dk' % (5 * round(max(5, eta) / 5.0))) if eta else ''
        tg.send(CHAT, T.PLAN_READY.format(sec=int(tm['duration']), parts=len(matrix), eta=eta_txt), note=False)


if __name__ == '__main__': main()
