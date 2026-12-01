"""Download the NEWEST stable Blender for Linux from blender.org and print the path of its executable.

    python gh/get_blender.py [--skip N]     N = skip the N newest versions (used as a fallback if the newest fails)

Tries mirrors/index pages and checks the SHA-256 when blender.org publishes one. Set BLENDER_VERSION=5.0.1 to pin."""
import hashlib, os, re, shutil, subprocess, sys, tarfile, time, urllib.request

BASES = ['https://download.blender.org/release/', 'https://mirror.clarkson.edu/blender/release/']
DEST = os.path.expanduser('~/blender')


def get(url, tries=4):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r:
                return r.read()
        except Exception as e:
            last = e; time.sleep(3 * (i + 1))
    raise last


def versions():
    """[(major, minor, patch, base, filename), ...] newest first."""
    out = []
    for base in BASES:
        try:
            idx = get(base).decode('utf8', 'ignore')
            lines = sorted({(int(a), int(b)) for a, b in re.findall(r'href="Blender(\d+)\.(\d+)/"', idx)}, reverse=True)
            for ma, mi in lines[:4]:
                sub = get(f'{base}Blender{ma}.{mi}/').decode('utf8', 'ignore')
                for a, b, c in set(re.findall(r'blender-(\d+)\.(\d+)\.(\d+)-linux-x64\.tar\.xz"', sub)):
                    out.append((int(a), int(b), int(c), f'{base}Blender{ma}.{mi}/', f'blender-{a}.{b}.{c}-linux-x64.tar.xz'))
            if out:
                break
        except Exception as e:
            print('index failed', base, e, file=sys.stderr)
    return sorted(set(out), reverse=True)


def sha_ok(path, base, fname):
    try:
        ver = re.search(r'blender-(\d+\.\d+\.\d+)', fname).group(1)
        txt = get(f'{base}blender-{ver}.sha256').decode()
        want = [l.split()[0] for l in txt.splitlines() if fname in l]
        if not want:
            return True
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        return h.hexdigest() == want[0]
    except Exception as e:
        print('sha check skipped:', e, file=sys.stderr)
        return True


def main():
    skip = int(sys.argv[sys.argv.index('--skip') + 1]) if '--skip' in sys.argv else 0
    pin = os.environ.get('BLENDER_VERSION', '').strip()
    vs = versions()
    if not vs:
        sys.exit('could not read the Blender download index')
    if pin:
        vs = [v for v in vs if '%d.%d.%d' % v[:3] == pin] or vs
    # newest patch of each of the newest minor lines
    seen, picks = set(), []
    for v in vs:
        if v[:2] not in seen:
            seen.add(v[:2]); picks.append(v)
    v = picks[min(skip, len(picks) - 1)]
    ma, mi, pa, base, fname = v
    root = os.path.join(DEST, '%d.%d.%d' % (ma, mi, pa))
    exe = os.path.join(root, 'blender')
    if not os.path.exists(exe):
        os.makedirs(DEST, exist_ok=True)
        tmp = os.path.join('/tmp', fname)
        print('downloading', base + fname, file=sys.stderr)
        subprocess.run(['curl', '-fsSL', '--retry', '4', '--retry-delay', '5', '-o', tmp, base + fname], check=True)
        if not sha_ok(tmp, base, fname):
            sys.exit('checksum mismatch for ' + fname)
        with tarfile.open(tmp) as t:
            t.extractall(DEST)
        os.rename(os.path.join(DEST, fname[:-len('.tar.xz')]), root)
        os.remove(tmp)
    print(exe)


if __name__ == '__main__':
    main()
