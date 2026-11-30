"""Runs in parallel with a render. Sends %0, %25, %50, %75 (the final %100 message is sent by finish.py)."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T

CHAT = os.environ['CHAT_ID']; RUN_ID = os.environ['RUN_ID']
W_PREP, W_RENDER, W_ASM = 8, 80, 12

def snapshot():
    jobs = tg.run_jobs(RUN_ID)
    prep = [j for j in jobs if j['name'] == 'prepare']
    prep_done = bool(prep) and prep[0]['status'] == 'completed'
    rj = [j for j in jobs if j['name'].startswith('render')]
    total = len(rj); done = sum(1 for j in rj if j['status'] == 'completed')
    frac = 0.0
    for j in rj:            # a running machine counts by how many of its steps are finished
        if j['status'] == 'in_progress':
            st = j.get('steps', []); frac += 0.8 * sum(1 for s in st if s['status'] == 'completed') / max(1, len(st))
    asm = [j for j in jobs if j['name'] == 'assemble']
    asm_pct = 0.0
    if asm:
        a = asm[0]
        if a['status'] == 'completed': asm_pct = 1.0
        elif a['status'] == 'in_progress':
            st = a.get('steps', []); asm_pct = 0.9 * (sum(1 for s in st if s['status'] == 'completed') / max(1, len(st)))
    pct = (W_PREP if prep_done else 0) + (W_RENDER * (done + frac) / total if total else 0) + W_ASM * asm_pct
    return min(99, pct), asm

def say(p): tg.send(CHAT, T.PROGRESS.format(pct=p, left=100 - p))

def main():
    say(0); sent = {0}; t_end = time.time() + 340 * 60
    while time.time() < t_end:
        try: pct, asm = snapshot()
        except Exception as e: print('snapshot error', e); time.sleep(20); continue
        if asm and asm[0]['status'] == 'completed': break
        crossed = [m for m in (25, 50, 75) if pct >= m and m not in sent]
        if crossed: m = max(crossed); say(m); sent.update(x for x in (25, 50, 75) if x <= m)
        time.sleep(30)

if __name__ == '__main__': main()
