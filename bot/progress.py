"""Progress numbers of a render run, from the GitHub job list. Used by poll.py for /status and the %25/%50/%75 messages
(there is no waiting 'progress' machine any more: all 20 machines draw)."""
W_PREP, W_RENDER, W_ASM = 8, 80, 12


def is_chunk(j):
    return j['name'] == 'render' or j['name'].startswith('render ')


def label_of(j):
    return j['name'][7:].strip() or j['name']


def _steps_frac(j):
    st = j.get('steps') or []
    return sum(1 for s in st if s.get('status') == 'completed') / max(1, len(st))


def snapshot(jobs):
    """dict(pct, stage, total, done, running[labels], queued, failed[labels]) for one render run."""
    prep = next((j for j in jobs if j['name'] == 'prepare'), None)
    asm = next((j for j in jobs if j['name'] == 'assemble'), None)
    chunks = [j for j in jobs if is_chunk(j)]
    total = len(chunks)
    done = [j for j in chunks if j['status'] == 'completed' and j.get('conclusion') == 'success']
    running = [j for j in chunks if j['status'] == 'in_progress']
    failed = [j for j in chunks if j['status'] == 'completed' and j.get('conclusion') not in ('success', 'skipped', 'cancelled')]
    queued = [j for j in chunks if j['status'] in ('queued', 'waiting', 'pending')]
    frac = sum(0.8 * _steps_frac(j) for j in running)
    prep_done = bool(prep) and prep['status'] == 'completed' and prep.get('conclusion') == 'success'
    asm_pct = 0.0
    if asm:
        if asm['status'] == 'completed' and asm.get('conclusion') == 'success': asm_pct = 1.0
        elif asm['status'] == 'in_progress': asm_pct = 0.9 * _steps_frac(asm)
    pct = (W_PREP if prep_done else (W_PREP * 0.5 * _steps_frac(prep) if prep and prep['status'] == 'in_progress' else 0)) \
        + (W_RENDER * (len(done) + frac) / total if total else 0) + W_ASM * asm_pct
    if not prep_done: stage = 'prepare'
    elif asm and asm['status'] == 'in_progress': stage = 'assemble'
    elif total and len(done) < total: stage = 'render'
    else: stage = 'assemble'
    return dict(pct=int(min(99, pct)), stage=stage, total=total, done=len(done), running=[label_of(j) for j in running],
                queued=len(queued), failed=[label_of(j) for j in failed])


def bar(pct, n=10):
    full = int(round(n * pct / 100.0))
    return '█' * full + '░' * (n - full)
