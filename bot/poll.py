"""Telegram poller. Started by GitHub Actions (poll.yml, woken every couple of minutes by cron-job.org).
It listens for ~100 seconds. The owner sends the MP3 and the story.json (script + staging made by Claude) in any
order. When both are present the render starts."""
import os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T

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
        rows = []
        for s_ in ('in_progress', 'queued'):
            for r in tg.runs('render.yml', s_): rows.append(T.STATUS_ROW.format(name=f"#{r['run_number']}", status='çalışıyor' if s_ == 'in_progress' else 'sırada'))
        pend = []
        if c.get('audio'): pend.append('🎧 MP3 bekliyor')
        if c.get('story'): pend.append('📄 story.json bekliyor')
        tg.send(chat_id, '\n'.join(rows + pend) if rows or pend else T.NO_JOBS); return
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

def main():
    if not tg.TOKEN: print('TELEGRAM_BOT_TOKEN is missing'); sys.exit(1)
    st = load_state(); end = time.time() + POLL_SECONDS; offset = None; handled = 0
    while time.time() < end:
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
