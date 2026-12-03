"""Telegram poller. Started by GitHub Actions (poll.yml, woken every couple of minutes by cron-job.org).
It listens for ~100 seconds. The owner sends the MP3 and the story.json (script + staging made by Claude) in any
order. When both are present the render starts."""
import os, sys, time, json, calendar
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T, progress as PR

ALLOWED = os.environ.get('ALLOWED_CHAT_ID', '').strip()
POLL_SECONDS = int(os.environ.get('POLL_SECONDS', '100'))
MAX_STORY_KB = 600
EXPIRE = 24 * 3600
AUDIO_EXT = ('.mp3', '.wav', '.m4a', '.ogg', '.oga', '.aac', '.flac', '.opus', '.mp4', '.mpeg')
STATE_DIR = os.environ.get('STATE_DIR', 'state'); STATE_FILE = os.path.join(STATE_DIR, 'pending.json')
changed = False

def load_state():
    try: return json.load(open(STATE_FILE))
    except Exception: return {}
def save_state(st):
    global changed
    os.makedirs(STATE_DIR, exist_ok=True); json.dump(st, open(STATE_FILE, 'w')); changed = True
def mark(): 
    global changed; changed = True

def kind_of(msg):
    if 'audio' in msg: a = msg['audio']; return ('audio', a['file_id'], a.get('file_size', 0))
    if 'voice' in msg: a = msg['voice']; return ('audio', a['file_id'], a.get('file_size', 0))
    if 'document' in msg:
        d = msg['document']; name = (d.get('file_name') or '').lower(); mt = d.get('mime_type') or ''
        if name.endswith(AUDIO_EXT) or mt.startswith('audio/'): return ('audio', d['file_id'], d.get('file_size', 0))
        return ('storyfile', d['file_id'], d.get('file_size', 0))
    if msg.get('text') and not msg['text'].startswith('/'): return ('text', msg['text'])
    return None

def read_story_file(file_id):
    """Returns (kind, data): ('plan', dict) for a valid story.json, ('text', None) for a plain text file, ('bad', None)."""
    path = f'/tmp/story_{int(time.time()*1000)}.bin'
    if not tg.download(file_id, path): return ('bad', None)
    raw = open(path, 'rb').read()
    if len(raw) > MAX_STORY_KB * 1024: return ('big', len(raw) // 1024)
    txt = None
    for enc in ('utf-8-sig', 'utf-16', 'cp1254', 'latin-1'):
        try: txt = raw.decode(enc); break
        except Exception: continue
    if not txt or not txt.strip(): return ('bad', None)
    if not txt.lstrip().startswith('{'): return ('text', None)
    try: plan = json.loads(txt)
    except Exception: return ('bad', None)
    beats = plan.get('beats') if isinstance(plan, dict) else None
    if not beats or not all(isinstance(b, dict) and str(b.get('text', '')).strip() for b in beats): return ('bad', None)
    return ('plan', plan)

def start_render(chat_id, story_file_id, audio_id):
    ok = tg.dispatch('render.yml', dict(chat_id=str(chat_id), story_file_id=story_file_id, audio_file_id=audio_id, quality='final', mode='user'))
    if not ok: tg.send(chat_id, '⚠️ GitHub işi başlatılamadı. Token izinlerini (Actions: Read and write) kontrol et.')
    return ok

def try_pair(chat_id, st):
    """If both an audio and a story are pending, start the render."""
    c = st.get(str(chat_id), {})
    if c.get('audio') and c.get('story'):
        ok = start_render(chat_id, c['story']['file_id'], c['audio']['file_id'])
        st[str(chat_id)] = {}
        return ok
    return False

def handle(msg, st):
    chat_id = msg['chat']['id']; text = (msg.get('text') or '').strip(); key = str(chat_id)
    cmd = text.split()[0].split('@')[0].lower() if text.startswith('/') else ''
    if cmd == '/id': tg.send(chat_id, T.ID_TEXT.format(chat_id=chat_id), note=False); return
    if not ALLOWED: tg.send(chat_id, T.NEED_ID.format(chat_id=chat_id), note=False); return
    if str(chat_id) != ALLOWED: tg.send(chat_id, T.NOT_ALLOWED, note=False); return
    c = st.setdefault(key, {})
    now = time.time()
    if c.get('ts') and now - c['ts'] > EXPIRE: c.clear()
    if cmd in ('/start', '/help'): tg.send(chat_id, T.HELP); return
    if cmd == '/clear': st[key] = {}; mark(); tg.send(chat_id, T.CLEARED); return
    if cmd in ('/test', '/testhd'):
        q = 'test' if cmd == '/test' else 'final'
        if tg.dispatch('render.yml', dict(chat_id=str(chat_id), story_file_id='', audio_file_id='', quality=q, mode='demo')): pass
        else: tg.send(chat_id, '⚠️ GitHub işi başlatılamadı. Token izinlerini kontrol et.')
        return
    if cmd == '/status':
        lines = []
        for r in tg.runs_recent('render.yml', 10):
            if r['status'] not in ('in_progress', 'queued', 'waiting', 'pending'): continue
            lines.append(status_text(r))
        pend = []
        if c.get('audio'): pend.append('🎧 MP3 bekliyor')
        if c.get('story'): pend.append('📄 story.json bekliyor')
        tg.send(chat_id, '\n\n'.join(lines + pend) if lines or pend else T.NO_JOBS, note=False); return
    if cmd == '/devam':
        tg.send(chat_id, resume_text(st), note=False); return
    if cmd == '/cancel':
        n = 0
        for s_ in ('in_progress', 'queued'):
            for r in tg.runs('render.yml', s_): n += 1 if tg.cancel(r['id']) else 0
        tg.send(chat_id, T.CANCELLED.format(n=n) if n else T.NO_JOBS); return
    k = kind_of(msg)
    if not k: return
    c['ts'] = now; mark()
    if k[0] == 'audio':
        if k[2] and k[2] > 20 * 1024 * 1024: tg.send(chat_id, T.AUDIO_TOO_BIG); return
        c['audio'] = dict(file_id=k[1])
        if c.get('story'): try_pair(chat_id, st)
        else: tg.send(chat_id, T.GOT_AUDIO)
    elif k[0] == 'storyfile':
        kind, data = read_story_file(k[1])
        if kind == 'text': tg.send(chat_id, T.NEED_PLAN); return
        if kind == 'big': tg.send(chat_id, T.TOO_BIG.format(kb=data, limit=MAX_STORY_KB)); return
        if kind != 'plan': tg.send(chat_id, T.BAD_STORY); return
        words = sum(len(str(b['text']).split()) for b in data['beats'])
        c['story'] = dict(file_id=k[1], beats=len(data['beats']), words=words)
        if c.get('audio'): try_pair(chat_id, st)
        else: tg.send(chat_id, T.GOT_STORY.format(beats=len(data['beats']), words=words))
    else:   # pasted text: this system needs the staged story.json
        if not c.get('hinted'): c['hinted'] = True; tg.send(chat_id, T.NEED_PLAN)


MAX_TRIES = 5                      # a failed chunk is drawn again by itself up to this many times


def status_text(r):
    """/status for one run: progress bar, which 5-second parts are being drawn, how many are done."""
    snap = PR.snapshot(tg.run_jobs(r['id']))
    head = T.STATUS_HEAD.format(n=r['run_number'], pct=snap['pct'], bar=PR.bar(snap['pct']))
    rows = [head]
    if snap['stage'] == 'prepare': rows.append(T.STATUS_PREPARE)
    elif snap['stage'] == 'assemble': rows.append(T.STATUS_ASSEMBLE)
    else:
        rows.append(T.STATUS_DONE.format(done=snap['done'], total=snap['total']))
        if snap['running']:
            shown = ', '.join(snap['running'][:4]); more = len(snap['running']) - 4
            rows.append(T.STATUS_RUNNING.format(parts=shown + (' (+%d)' % more if more > 0 else '')))
        if snap['queued']: rows.append(T.STATUS_QUEUED.format(n=snap['queued']))
    if r.get('run_attempt', 1) > 1: rows.append(T.STATUS_RETRY.format(n=r['run_attempt']))
    return '\n'.join(rows)


def _failed_report(r, jobs):
    failed = [j for j in jobs if j.get('conclusion') == 'failure']
    prep_failed = any(j['name'] == 'prepare' for j in failed)
    labels = [PR.label_of(j) for j in failed if PR.is_chunk(j)]
    tail = ''
    if failed: tail = tg.job_log_tail(failed[0]['id'])
    return failed, prep_failed, labels, tail


def watch(st, chat_id, force_resume=False):
    """Watches the render runs: sends %25/%50/%75, re-runs failed jobs by itself, reports only when it truly gave up."""
    import html
    w = st.setdefault('_watch', {})
    now = time.time(); out = None
    for r in tg.runs_recent('render.yml', 12):
        rid = str(r['id'])
        try: age = now - calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ'))
        except Exception: age = 0
        info = w.setdefault(rid, {})
        if r['status'] in ('in_progress', 'queued', 'waiting', 'pending'):
            snap = PR.snapshot(tg.run_jobs(r['id']))
            sent = info.setdefault('sent', [])
            crossed = [m for m in (25, 50, 75) if snap['pct'] >= m and m not in sent]
            if crossed and snap['stage'] != 'prepare':
                m = max(crossed); sent.extend(x for x in (25, 50, 75) if x <= m)
                tg.send(chat_id, T.PROGRESS.format(pct=m, left=100 - m), note=False); mark()
        elif r['status'] == 'completed' and r.get('conclusion') == 'failure' and age < 36 * 3600:
            attempt = r.get('run_attempt', 1)
            if info.get('handled') == attempt and not force_resume: continue
            if force_resume and out is not None: continue
            jobs = tg.run_jobs(r['id'])
            failed, prep_failed, labels, tail = _failed_report(r, jobs)
            if force_resume: info['base'] = attempt; out = 'resumed'
            used = attempt - info.get('base', 1) + 1
            url = r.get('html_url', '')
            if prep_failed and not force_resume:
                info['handled'] = attempt; mark()
                tg.send(chat_id, T.PREP_FAILED.format(tail=html.escape(tail or '-')), note=False)
            elif used < MAX_TRIES or force_resume:
                if tg.rerun_failed(r['id']):
                    info['handled'] = attempt; mark()
                    if not force_resume:
                        tg.send(chat_id, T.RETRYING.format(parts=(', '.join(labels[:6]) + (' ...' if len(labels) > 6 else '')) if labels else 'bir aşama',
                                                          k=used + 1, m=MAX_TRIES), note=False)
                else:
                    out = None if force_resume else out
            else:
                info['handled'] = attempt; mark()
                tg.send(chat_id, T.GAVE_UP.format(k=MAX_TRIES, parts=', '.join(labels[:6]) if labels else 'bir aşama', tail=html.escape(tail or '-')), note=False)
        elif r['status'] == 'completed' and r.get('conclusion') == 'success':
            info['done'] = True
    for rid in list(w):                                 # keep the state small
        if len(w) > 30 and w[rid].get('done'): del w[rid]
    return out


def resume_text(st):
    out = watch(st, ALLOWED, force_resume=True)
    return T.RESUMED if out else T.NOTHING_TO_RESUME

def main():
    if not tg.TOKEN: print('TELEGRAM_BOT_TOKEN is missing'); sys.exit(1)
    st = load_state(); end = time.time() + POLL_SECONDS; offset = None; handled = 0; last_watch = 0.0
    while time.time() < end:
        if ALLOWED and time.time() - last_watch > 55:
            last_watch = time.time()
            try: watch(st, ALLOWED)
            except Exception as e: print('watch error', repr(e))
        ups = tg.get_updates(offset, timeout=min(25, max(1, int(end - time.time()))))
        for u in ups:
            offset = u['update_id'] + 1
            msg = u.get('message')
            if not msg: continue
            try: handle(msg, st); handled += 1
            except Exception as e: print('handler error', repr(e))
        if ups: tg.get_updates(offset, timeout=0)
        if changed: save_state(st)
    if changed: save_state(st)
    go = os.environ.get('GITHUB_OUTPUT')
    if go: open(go, 'a').write(f"changed={'true' if changed else 'false'}\n")
    print('poll finished, handled', handled)

if __name__ == '__main__': main()
