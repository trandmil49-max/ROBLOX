"""Telegram poller. Started by GitHub Actions (poll.yml, woken every couple of minutes by cron-job.org).
It listens for ~100 seconds. The owner can send the MP3 and the script in any order; the script may be pasted text
(even split into several Telegram messages) or a .txt file. When both are present the render starts."""
import os, sys, time, json, base64
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'engine'))
import tg, messages as T
import story as S

ALLOWED = os.environ.get('ALLOWED_CHAT_ID', '').strip()
POLL_SECONDS = int(os.environ.get('POLL_SECONDS', '100'))
SETTLE = 6.0            # seconds without new text before pasted text counts as complete
MAX_STORY_CHARS = 60000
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
    path = f'/tmp/story_{int(time.time()*1000)}.txt'
    if not tg.download(file_id, path): return None
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'utf-16', 'cp1254', 'latin-1'):
        try: return raw.decode(enc)
        except Exception: continue
    return None

def story_info(text):
    st = S.parse_story(text)
    words = sum(len(s['narr'].split()) for s in st['shots'])
    return st, words

def start_render(chat_id, story_text, audio_id):
    if len(story_text) > MAX_STORY_CHARS: tg.send(chat_id, T.TOO_BIG.format(chars=len(story_text), limit=MAX_STORY_CHARS)); return False
    st, words = story_info(story_text)
    if not st['shots']: tg.send(chat_id, T.BAD_STORY); return False
    b64 = base64.b64encode(story_text.encode('utf-8')).decode()
    ok = tg.dispatch('render.yml', dict(chat_id=str(chat_id), story_b64=b64, audio_file_id=audio_id, quality='final', mode='user'))
    if not ok: tg.send(chat_id, '⚠️ GitHub işi başlatılamadı. Token izinlerini (Actions: Read and write) kontrol et.')
    return ok

def try_pair(chat_id, st, announce_story=None):
    """If both an audio and a finished story are pending, start the render."""
    c = st.get(str(chat_id), {})
    if c.get('audio') and c.get('story'):
        ok = start_render(chat_id, c['story'], c['audio']['file_id'])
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
        if tg.dispatch('render.yml', dict(chat_id=str(chat_id), story_b64='', audio_file_id='', quality=q, mode='demo')): pass
        else: tg.send(chat_id, '⚠️ GitHub işi başlatılamadı. Token izinlerini kontrol et.')
        return
    if cmd == '/status':
        rows = []
        for s_ in ('in_progress', 'queued'):
            for r in tg.runs('render.yml', s_): rows.append(T.STATUS_ROW.format(name=f"#{r['run_number']}", status='çalışıyor' if s_ == 'in_progress' else 'sırada'))
        pend = []
        if c.get('audio'): pend.append('🎧 MP3 bekliyor')
        if c.get('story'): pend.append('📝 senaryo bekliyor')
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
        txt = read_story_file(k[1])
        if not txt or not txt.strip(): tg.send(chat_id, T.BAD_STORY); return
        c['story'] = txt; c.pop('parts', None)
        if c.get('audio'): try_pair(chat_id, st)
        else:
            s_, w = story_info(txt); tg.send(chat_id, T.GOT_STORY.format(words=w, shots=len(s_['shots'])))
    else:   # pasted text (may arrive as several messages)
        parts = c.setdefault('parts', [])
        if not parts and len(k[1]) < 40: tg.send(chat_id, T.HINT_TEXT); return
        parts.append(k[1]); c['parts_ts'] = now

def settle(st):
    now = time.time()
    for key, c in list(st.items()):
        if c.get('parts') and now - c.get('parts_ts', now) >= SETTLE:
            txt = '\n'.join(c.pop('parts')); c.pop('parts_ts', None); c['story'] = txt; mark()
            if c.get('audio'): try_pair(int(key), st)
            else:
                s_, w = story_info(txt); tg.send(int(key), T.GOT_STORY.format(words=w, shots=len(s_['shots'])))

def main():
    if not tg.TOKEN: print('TELEGRAM_BOT_TOKEN is missing'); sys.exit(1)
    st = load_state(); end = time.time() + POLL_SECONDS; offset = None; handled = 0
    settle(st)
    while time.time() < end:
        pending_parts = any(c.get('parts') for c in st.values())
        ups = tg.get_updates(offset, timeout=3 if pending_parts else min(25, max(1, int(end - time.time()))))
        for u in ups:
            offset = u['update_id'] + 1
            msg = u.get('message')
            if not msg: continue
            try: handle(msg, st); handled += 1
            except Exception as e: print('handler error', repr(e))
        if ups: tg.get_updates(offset, timeout=0)
        settle(st)
        if changed: save_state(st)
    # a story that is still being pasted when the job ends is finished by the next run
    if changed: save_state(st)
    go = os.environ.get('GITHUB_OUTPUT')
    if go: open(go, 'a').write(f"changed={'true' if changed else 'false'}\n")
    print('poll finished, handled', handled)

if __name__ == '__main__': main()
