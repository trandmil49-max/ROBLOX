"""Word timings for narration in any language (Turkish first), used instead of the English-only pocketsphinx aligner.

faster-whisper listens to the recording and gives every spoken word a start/end time. Those words are then matched,
in order, to the words of the script (spelling differences are tolerated), so captions always show the SCRIPT's words
at the moments the narrator really says them. Words that cannot be matched get None; the engine's fill() then spreads
them sensibly between their neighbours. If Whisper cannot run at all, every word is None and fill() spreads the
whole script evenly over the recording (rough, but never wrong text)."""
import difflib, os, re, sys, unicodedata
import numpy as np
from scipy.signal import resample_poly

TR = str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosucgiosuaiu')


def fold(w):
    """lowercase, Turkish letters -> ASCII, letters and digits only."""
    w = w.replace('İ', 'i').replace('I', 'ı').lower().translate(TR)
    w = unicodedata.normalize('NFKD', w)
    return re.sub(r'[^a-z0-9]', '', w)


def match(toks, words):
    """toks: script tokens. words: [(folded, start, end)] heard. -> [[s, e] or None per token]."""
    ref = [fold(t) for t in toks]; hyp = [w[0] for w in words]
    T = [None] * len(toks)
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    blocks = sm.get_matching_blocks()
    prev_i = prev_j = 0
    for i, j, n in blocks:
        # words between two exact blocks: pair them up by similarity (monotonic dynamic programming)
        gi, gj = range(prev_i, i), range(prev_j, j)
        if len(gi) and len(gj):
            R, H = [ref[k] for k in gi], [hyp[k] for k in gj]
            sc = [[0.0] * (len(H) + 1) for _ in range(len(R) + 1)]; bk = [[None] * (len(H) + 1) for _ in range(len(R) + 1)]
            for a in range(1, len(R) + 1):
                for b in range(1, len(H) + 1):
                    r = difflib.SequenceMatcher(None, R[a - 1], H[b - 1]).ratio()
                    cand = [(sc[a - 1][b], 'u'), (sc[a][b - 1], 'l'), (sc[a - 1][b - 1] + (r if r >= 0.5 else -9), 'd')]
                    sc[a][b], bk[a][b] = max(cand, key=lambda x: x[0])
            a, b = len(R), len(H)
            while a > 0 and b > 0:
                m = bk[a][b]
                if m == 'd':
                    if sc[a][b] > sc[a - 1][b - 1]:
                        k, l = gi[a - 1], gj[b - 1]; T[k] = [words[l][1], words[l][2]]
                    a -= 1; b -= 1
                elif m == 'u': a -= 1
                else: b -= 1
        for k in range(n):
            T[i + k] = [words[j + k][1], words[j + k][2]]
        prev_i, prev_j = i + n, j + n
    return [[round(t[0], 3), round(t[1], 3)] if t else None for t in T]


def make_aligner(lang='tr'):
    cache = {}
    model_holder = {}

    def hear(a):
        from faster_whisper import WhisperModel
        if 'm' not in model_holder:
            model_holder['m'] = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
        pcm = np.clip(resample_poly(a, 2, 3), -1, 1).astype(np.float32)          # 24 kHz -> 16 kHz
        segs, _ = model_holder['m'].transcribe(pcm, language=lang, word_timestamps=True, beam_size=5, vad_filter=False,
                                               condition_on_previous_text=False, initial_prompt=os.environ.get('WHISPER_PROMPT') or None)
        return [(fold(w.word), float(w.start), float(w.end)) for s in segs for w in (s.words or []) if fold(w.word)]

    def align(a, toks):
        key = (len(a), len(toks))
        if key not in cache:
            try:
                words = hear(a)
                print('whisper heard %d words for %d script words' % (len(words), len(toks)), file=sys.stderr)
                cache[key] = match(toks, words)
            except Exception as e:
                print('WHISPER FAILED (%r): timing the words evenly instead' % (e,), file=sys.stderr)
                cache[key] = [None] * len(toks)
        return cache[key]
    return align
