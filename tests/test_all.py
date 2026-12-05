"""Offline checks (no Telegram, no GitHub, no Blender):  python tests/test_all.py   (run from a full tree: engine + repo + overlay)"""
import os, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('TELEGRAM_BOT_TOKEN', 'x'); os.environ.setdefault('GITHUB_REPOSITORY', 'a/b'); os.environ.setdefault('ALLOWED_CHAT_ID', '1')
os.environ['STATE_DIR'] = '/tmp/state_test'
for p in ('bot', 'gh'):
    sys.path.insert(0, os.path.join(ROOT, p))
import progress as PR, plan_fix, catalog


def job(name, status='completed', concl='success', steps=0):
    return dict(name=name, status=status, conclusion=concl, id=1, steps=[dict(status='completed')] * steps)


def test_progress():
    jobs = [job('prepare')] + [job('render %d-%d sn' % (i * 5, i * 5 + 5)) for i in range(4)] + [job('render 20-25 sn', 'in_progress', None, 3), job('render 25-30 sn', 'queued', None), job('assemble', 'queued', None)]
    s = PR.snapshot(jobs)
    assert s['total'] == 6 and s['done'] == 4 and s['running'] == ['20-25 sn'] and s['queued'] == 1 and s['stage'] == 'render', s
    assert 8 < s['pct'] < 90 and PR.bar(50) == '█████░░░░░'


def test_plan_fix():
    plan = {'beats': [{'text': 'a b c', 'set': 'nope', 'turkeys': [{'id': 'k', 'style': 'kedi:#aa8844', 'at': [0, 0, 0]}]}]}
    plan_fix.normalize(plan, known_sets={'baseplate'}, log=lambda m: None)
    assert plan['beats'][0]['set'] == 'baseplate' and plan['beats'][0]['turkeys'][0]['style'] == 'cat:#aa8844'
    out = plan_fix.parse_check('beat  0 b00   0.00- 3.00 park  \n    - bodies overlap: a + b at 1.00s (0.52 studs)\nbeat  1 b01  3.0-4.0 park ok\n')
    assert out == {0: ['bodies overlap: a + b at 1.00s (0.52 studs)']}


def test_catalog():
    cat = catalog.load()
    assert len(cat) >= 100
    for k, v in cat.items():
        assert v['spec']['name'] == k and 'like' in v['spec'] and v['desc'] and v['pool'] in ('town', 'gorilla'), k
    plan = {'beats': [{'text': 'x y', 'place': {'ben': [0, 0, 0]}}], 'cast': {'ben': 'leo_boy'}}
    assert 'leo_boy' in catalog.used_avatars(plan)
    extras, fol = catalog.pick_crowd(cat, plan)
    assert len(extras) == 16 and len(fol) == 8 and all(cat[e]['pool'] == 'town' and e != 'leo_boy' for e in extras + fol)
    plan2 = {'beats': [{'text': 'x y'}], 'cast': {'dad': 'big_boss_dad'}}
    assert catalog.pool_of(cat, plan2) == 'gorilla'
    ex2, fo2 = catalog.pick_crowd(cat, plan2)
    assert all(cat[e]['pool'] == 'gorilla' for e in ex2 + fo2)


# ---------------------------------------------------------------- the bot, with a fake Telegram and a fake GitHub
class Fake:
    """Replaces tg: records every message, reaction, edit and dispatch; GitHub runs are scripted."""
    def __init__(self):
        self.sent, self.edits, self.reacts, self.dispatched, self.reruns, self.cancelled = [], [], [], [], [], []
        self.runs, self.jobs, self.mid = [], {}, 100
    def send(self, chat, txt, note=False, **k): self.mid += 1; self.sent.append(txt); return self.mid
    def edit(self, chat, mid, txt): self.edits.append((mid, txt)); return True
    def react(self, chat, mid, emoji='👍'): self.reacts.append(mid)
    def dispatch(self, wf, inputs, ref=None): self.dispatched.append(inputs); return True
    def runs_recent(self, wf, n=10): return self.runs
    def run_jobs(self, rid): return self.jobs.get(rid, [])
    def rerun_failed(self, rid): self.reruns.append(rid); return True
    def cancel(self, rid): self.cancelled.append(rid); return True
    def download(self, fid, dest):
        open(dest, 'w').write(json.dumps({'beats': [{'text': 'bir iki'}]})); return dest


def fresh():
    import poll, tg
    f = Fake()
    for n in ('send', 'edit', 'react', 'dispatch', 'runs_recent', 'run_jobs', 'rerun_failed', 'cancel', 'download'):
        setattr(tg, n, getattr(f, n))
    poll.mark = lambda: None
    return poll, f, {}


def run(status='in_progress', concl=None, attempt=1, rid=7, n=12):
    return dict(id=rid, run_number=n, status=status, conclusion=concl, run_attempt=attempt, html_url='u',
                created_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))


def msg(text=None, audio=False, doc=False, mid=1):
    m = dict(chat=dict(id=1), message_id=mid)
    if text: m['text'] = text
    if audio: m['audio'] = dict(file_id='A', file_size=1000)
    if doc: m['document'] = dict(file_id='S', file_name='story.json', file_size=500)
    return m


def test_flow_is_quiet():
    """MP3 then story.json -> exactly ONE message (the start notice), a silent tick on the first file, one dispatch."""
    poll, f, st = fresh()
    poll.handle(msg(audio=True, mid=1), st)
    assert f.sent == [] and f.reacts == [1] and f.dispatched == [], (f.sent, f.reacts)
    poll.handle(msg(doc=True, mid=2), st)
    assert len(f.sent) == 1 and 'Çizim başlıyor' in f.sent[0], f.sent
    assert len(f.dispatched) == 1 and f.dispatched[0]['story_file_id'] == 'S' and f.dispatched[0]['audio_file_id'] == 'A'
    assert f.dispatched[0]['notice_id'] == '101' and f.dispatched[0]['mode'] == 'user'
    poll.handle(msg(doc=True, mid=3), st); poll.handle(msg(audio=True, mid=4), st)       # the other order, second video
    assert len(f.dispatched) == 1, 'a second video must wait in the queue, not start in parallel'
    assert len(st['_queue']) == 1 and 'sıra' in f.sent[-1]


def test_queue_runs_one_at_a_time():
    poll, f, st = fresh()
    f.runs = [run('in_progress')]
    poll.handle(msg(audio=True), st); poll.handle(msg(doc=True), st)
    assert f.dispatched == [] and len(st['_queue']) == 1
    f.runs = [run('completed', 'success')]; st['_last_dispatch'] = 0
    poll.pump(st)
    assert len(f.dispatched) == 1 and st['_queue'] == []
    poll.handle(msg(audio=True), st); poll.handle(msg(doc=True), st)                       # lag right after a dispatch
    f.runs = []
    poll.pump(st)
    assert len(f.dispatched) == 1, 'GitHub may not list a just-started run yet: wait'


def test_progress_messages():
    poll, f, st = fresh()
    f.runs = [run('in_progress')]
    f.jobs[7] = [job('prepare')] + [job('render %d' % i) for i in range(10)] + [job('render x', 'queued', None)] * 10 + [job('assemble', 'queued', None)]
    poll.watch(st, '1'); poll.watch(st, '1')
    assert f.sent == ['⏳ <b>%25 bitti</b>, %75 kaldı'], f.sent
    f.jobs[7] = [job('prepare')] + [job('render %d' % i) for i in range(20)] + [job('assemble', 'queued', None)]
    poll.watch(st, '1')
    assert f.sent[-1].startswith('⏳ <b>%75') and len(f.sent) == 2, f.sent             # %50 skipped when jumped over: only the highest


def test_failures_are_silent():
    poll, f, st = fresh()
    for attempt in range(1, poll.MAX_TRIES):
        f.runs = [run('completed', 'failure', attempt)]
        poll.watch(st, '1')
    assert f.reruns == [7] * (poll.MAX_TRIES - 1) and f.sent == [], (len(f.reruns), f.sent)
    f.runs = [run('completed', 'failure', poll.MAX_TRIES)]
    poll.watch(st, '1')
    assert len(f.sent) == 1 and 'devam' in f.sent[0]
    poll.watch(st, '1'); assert len(f.sent) == 1
    f.runs = [run('completed', 'cancelled', 3)]
    poll.watch(st, '1'); assert len(f.sent) == 1 and f.reruns == [7] * (poll.MAX_TRIES - 1)


def test_status_only_overall():
    poll, f, st = fresh()
    f.runs = [run('in_progress')]
    f.jobs[7] = [job('prepare')] + [job('render %d' % i) for i in range(10)] + [job('render x', 'queued', None)] * 10 + [job('assemble', 'queued', None)]
    txt = poll.status_text(st)
    assert 'Genel ilerleme' in txt and 'parça' not in txt and 'deneme' not in txt, txt
    f.runs = []; assert poll.status_text(st) == 'Çalışan iş yok.'


def test_no_scary_texts():
    import messages as T
    for name in dir(T):
        v = getattr(T, name)
        if isinstance(v, str):
            assert 'başarısız oldu' not in v and 'yeniden deniyorum' not in v and 'GitHub kaydına' not in v, name


def test_caption():
    import finish
    c = finish.caption_of({'title': 'Shadow Tag 👤', 'hashtags': '#shorts #roblox'})
    assert c == 'Shadow Tag 👤\n\n#shorts #roblox'
    assert finish.caption_of({}) == '🎬'


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_'):
            f(); print('ok', n)
