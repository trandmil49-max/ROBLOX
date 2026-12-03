"""Offline checks (no Telegram, no GitHub, no Blender):  python tests/test_all.py   (run from a full tree: engine + repo + overlay)"""
import os, sys, json, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('TELEGRAM_BOT_TOKEN', 'x'); os.environ.setdefault('GITHUB_REPOSITORY', 'a/b'); os.environ.setdefault('ALLOWED_CHAT_ID', '1')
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
    assert len(cat) >= 600
    for k, v in cat.items():
        assert v['spec']['name'] == k and 'like' in v['spec'] and v['desc'], k
    plan = {'beats': [{'text': 'x y', 'place': {'ben': [0, 0, 0]}}], 'cast': {'ben': next(iter(cat))}}
    assert next(iter(cat)) in catalog.used_avatars(plan)
    extras, fol = catalog.pick_crowd(cat, plan)
    assert len(extras) == 16 and len(fol) == 8 and all(e in cat for e in extras + fol)


def test_poll_watch():
    import poll, tg
    sent, reruns = [], []
    tg.send = lambda chat, txt, **k: sent.append(txt)
    tg.runs_recent = lambda wf, n=10: [dict(id=7, run_number=12, status='completed', conclusion='failure', run_attempt=1, created_at=__import__('time').strftime('%Y-%m-%dT%H:%M:%SZ', __import__('time').gmtime()), html_url='u')]
    tg.run_jobs = lambda rid: [job('prepare'), job('render 5-10 sn', concl='failure'), job('assemble', concl='skipped')]
    tg.job_log_tail = lambda jid, lines=8: 'boom'
    tg.rerun_failed = lambda rid: reruns.append(rid) or True
    poll.mark = lambda: None
    st = {}
    poll.watch(st, '1')
    assert reruns == [7] and '5-10 sn' in sent[-1] and '2/5' in sent[-1], sent
    poll.watch(st, '1')                                   # same attempt: no second re-run
    assert reruns == [7]
    tg.runs_recent = lambda wf, n=10: [dict(id=7, run_number=12, status='completed', conclusion='failure', run_attempt=5, created_at=__import__('time').strftime('%Y-%m-%dT%H:%M:%SZ', __import__('time').gmtime()), html_url='u')]
    poll.watch(st, '1')
    assert reruns == [7] and 'devam' in sent[-1], sent[-1]
    assert poll.resume_text(st) and reruns == [7, 7]


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_'):
            f(); print('ok', n)
