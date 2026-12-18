"""Read-only audit of DBSCANSD outputs. Usage: python -I audit_outputs.py <repo_src_dir>"""
import sys, os, csv, hashlib
from collections import Counter

src = sys.argv[1]

def load(path):
    raw = open(path, 'rb').read()
    crlf = raw.count(b'\r\n'); cr = raw.count(b'\r') - crlf; lf = raw.count(b'\n') - crlf
    norm = raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    lines = norm.decode().split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]
    return raw, norm, lines, (crlf, cr, lf)

def analyse(name):
    p = os.path.join(src, name)
    raw, norm, lines, eol = load(p)
    hdr = lines[0]
    hdr_count = sum(1 for l in lines if l == hdr)
    rows = [l.split(',') for l in lines[1:] if l != hdr]
    idx = [int(r[0]) for r in rows]
    restarts = sum(1 for a, b in zip(idx, idx[1:]) if b < a)
    print(f"\n== {name}")
    print(f"  EOL (CRLF, CR-only, LF): {eol}; header: {hdr!r} x{hdr_count}")
    print(f"  data rows: {len(rows)}; distinct clusters: {len(set(idx))}; "
          f"index range {min(idx)}..{max(idx)}; non-monotonic index drops: {restarts}")
    print(f"  sha256(normalised): {hashlib.sha256(norm).hexdigest()}")
    cols = hdr.split(',')
    for ci, c in enumerate(cols[1:], 1):
        v = [float(r[ci]) for r in rows]
        print(f"   {c:15s} min {min(v):.6f} max {max(v):.6f}")
    return norm, lines, rows, cols

def compare(mine, ref):
    m_norm, m_lines, m_rows, cols = analyse(mine)
    r_norm, r_lines, r_rows, _ = analyse(ref)
    print(f"\n-- {mine} vs {ref}")
    print(f"  byte-identical after EOL normalisation: {m_norm == r_norm}")
    if m_norm != r_norm:
        if len(m_rows) != len(r_rows):
            print(f"  row count differs: {len(m_rows)} vs {len(r_rows)} -> no row-wise numeric diff")
            return
        diff_lines = sum(1 for a, b in zip(m_lines, r_lines) if a != b)
        print(f"  differing lines: {diff_lines}")
        for ci, c in enumerate(cols):
            mx = max(abs(float(a[ci]) - float(b[ci])) for a, b in zip(m_rows, r_rows))
            print(f"   max |diff| {c:15s} = {mx:.3e}")

def toy_range():
    lo = [1e9, 1e9]; hi = [-1e9, -1e9]; n = Counter()
    with open(os.path.join(src, 'toy_data.csv')) as f:
        r = csv.reader(f); h = next(r)
        print("\n== toy_data.csv header:", h)
        for row in r:
            sog = 0.0 if row[2] == 'None' else float(row[2])
            n['moving' if sog > 0.5 else 'stopping'] += 1
            for k, col in enumerate((3, 4)):
                x = float(row[col]); lo[k] = min(lo[k], x); hi[k] = max(hi[k], x)
    print(f"  lon {lo[0]}..{hi[0]}  lat {lo[1]}..{hi[1]}  rows by SOG class: {dict(n)}")

toy_range()
compare('output_movingclusters.csv', 'test_out_moving_clusters.csv')
compare('output_gv.csv', 'test_out_gv.csv')
analyse('test_out_stoppingclusters.csv')
for extra in ('output_stoppingclusters.csv',):
    print(f"\n{extra} exists: {os.path.exists(os.path.join(src, extra))}")
