"""Minimal Telegram + GitHub API helpers (requests only)."""
import os, json, time, requests

TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
API = f'https://api.telegram.org/bot{TOKEN}'
FILE_API = f'https://api.telegram.org/file/bot{TOKEN}'
GH = 'https://api.github.com'
REPO = os.environ.get('GITHUB_REPOSITORY', '')
GH_TOKEN = os.environ.get('GITHUB_TOKEN', '') or os.environ.get('GH_TOKEN', '')


def token_note():
    """A footer ONLY when the GitHub token is about to expire (secret TOKEN_EXPIRES = YYYY-MM-DD). Otherwise nothing."""
    import datetime
    raw = os.environ.get('TOKEN_EXPIRES', '').strip()
    if not raw: return ''
    try: d = datetime.date.fromisoformat(raw)
    except ValueError: return ''
    left = (d - datetime.date.today()).days
    if left < 0: return f'\n\n<i>🔴 GitHub token {-left} gün önce bitti! Hemen yeni token al.</i>'
    if left <= 14: return f'\n\n<i>🟠 GitHub token {d.strftime("%d.%m.%Y")} tarihinde bitiyor ({left} gün kaldı). Yeni token al!</i>'
    return ''


def call(method, **params):
    if not TOKEN:
        print('[no telegram token] would call', method, str(params)[:120]); return None
    for _ in range(3):
        try:
            r = requests.post(f'{API}/{method}', json=params, timeout=40)
            data = r.json()
            if data.get('ok'): return data['result']
            if data.get('error_code') == 429: time.sleep(data.get('parameters', {}).get('retry_after', 3)); continue
            print('telegram error', method, data); return None
        except Exception as e:
            print('telegram exception', method, e); time.sleep(2)
    return None


def send(chat_id, text, note=False, **kw):
    """Sends a message; returns its message_id (or None)."""
    if note and len(text) < 3800: text = text + token_note()
    r = call('sendMessage', chat_id=chat_id, text=text, parse_mode='HTML', disable_web_page_preview=True, **kw)
    return r.get('message_id') if isinstance(r, dict) else None


def edit(chat_id, message_id, text):
    """Changes the text of a message we sent (no new message, no notification). True when done."""
    if not message_id: return False
    return call('editMessageText', chat_id=chat_id, message_id=int(message_id), text=text, parse_mode='HTML',
                disable_web_page_preview=True) is not None


def react(chat_id, message_id, emoji='👍'):
    """A silent 'received' tick on the owner's own message (a reaction, not a message). Failure is harmless."""
    try: call('setMessageReaction', chat_id=chat_id, message_id=message_id, reaction=[{'type': 'emoji', 'emoji': emoji}])
    except Exception: pass


def get_updates(offset=None, timeout=25):
    params = dict(timeout=timeout, allowed_updates=['message'])
    if offset is not None: params['offset'] = offset
    try:
        r = requests.post(f'{API}/getUpdates', json=params, timeout=timeout + 15)
        d = r.json()
        return d.get('result', []) if d.get('ok') else []
    except Exception as e:
        print('getUpdates failed', e); return []


def download(file_id, dest):
    info = call('getFile', file_id=file_id)
    if not info: return None
    r = requests.get(f"{FILE_API}/{info['file_path']}", timeout=120); r.raise_for_status()
    with open(dest, 'wb') as f: f.write(r.content)
    return dest


def send_video(chat_id, path, caption='', duration=None, width=None, height=None):
    """Uploads the finished video (Telegram bots accept up to 50 MB). Tries 3 times. True when delivered."""
    if not TOKEN: return False
    caption = caption[:1000]
    for attempt in range(3):
        try:
            with open(path, 'rb') as f:
                data = dict(chat_id=chat_id, caption=caption, parse_mode='HTML', supports_streaming='true')
                if duration: data['duration'] = int(duration)
                if width: data['width'] = width
                if height: data['height'] = height
                r = requests.post(f'{API}/sendVideo', data=data, files={'video': f}, timeout=900)
            if r.json().get('ok'): return True
            print('sendVideo refused', r.text[:300])
        except Exception as e:
            print('sendVideo error', repr(e))
        time.sleep(5 * (attempt + 1))
    return False


def gh_headers():
    return {'Authorization': f'Bearer {GH_TOKEN}', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}


def dispatch(workflow, inputs, ref=None):
    ref = ref or os.environ.get('GITHUB_REF_NAME', 'main')
    r = requests.post(f'{GH}/repos/{REPO}/actions/workflows/{workflow}/dispatches', headers=gh_headers(), json=dict(ref=ref, inputs=inputs), timeout=30)
    print('dispatch', workflow, r.status_code, r.text[:200])
    return r.status_code in (200, 201, 204)


def runs(workflow, status=None):
    p = {'per_page': 20}
    if status: p['status'] = status
    r = requests.get(f'{GH}/repos/{REPO}/actions/workflows/{workflow}/runs', headers=gh_headers(), params=p, timeout=30)
    return r.json().get('workflow_runs', []) if r.status_code == 200 else []


def cancel(run_id):
    return requests.post(f'{GH}/repos/{REPO}/actions/runs/{run_id}/cancel', headers=gh_headers(), timeout=30).status_code in (200, 202)


def run_jobs(run_id):
    """All jobs of the latest attempt of a run (paged: a long video has more than 100 chunks)."""
    jobs = []
    for page in range(1, 8):
        try:
            r = requests.get(f'{GH}/repos/{REPO}/actions/runs/{run_id}/jobs', headers=gh_headers(), params={'per_page': 100, 'page': page}, timeout=30)
        except Exception as e:
            print('run_jobs error', e); break
        if r.status_code != 200: break
        got = r.json().get('jobs', [])
        jobs += got
        if len(got) < 100: break
    return jobs


def runs_recent(workflow, n=15):
    """Newest runs of a workflow, whatever their state."""
    try:
        r = requests.get(f'{GH}/repos/{REPO}/actions/workflows/{workflow}/runs', headers=gh_headers(), params={'per_page': n}, timeout=30)
        return r.json().get('workflow_runs', []) if r.status_code == 200 else []
    except Exception as e:
        print('runs_recent error', e); return []


def rerun_failed(run_id):
    """Re-run only the failed jobs of a finished run (finished chunks are kept)."""
    try:
        r = requests.post(f'{GH}/repos/{REPO}/actions/runs/{run_id}/rerun-failed-jobs', headers=gh_headers(), timeout=30)
        print('rerun-failed-jobs', run_id, r.status_code, r.text[:200])
        return r.status_code in (200, 201, 202, 204)
    except Exception as e:
        print('rerun error', e); return False
