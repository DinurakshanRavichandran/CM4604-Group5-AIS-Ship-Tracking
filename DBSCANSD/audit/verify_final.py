"""Verify DBSCANSD final outputs against the authors' test_out files (read-only).
Usage: python -I verify_final.py <repo_src_dir> <final_outputs_dir>
"""
import sys, os

src, out = sys.argv[1], sys.argv[2]

def load(path):
    raw = open(path, 'rb').read()
    norm = raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    lines = norm.decode().split('\n')
    if lines[-1] == '':
        lines = lines[:-1]
    return norm, lines

def stats(path):
    norm, lines = load(path)
    hdr = lines[0]
    rows = [l.split(',') for l in lines[1:]]
    idx = [int(r[0]) for r in rows]
    return dict(norm=norm, lines=lines, hdr=hdr, rows=rows,
                hdr_count=sum(l == hdr for l in lines),
                restarts=sum(b < a for a, b in zip(idx, idx[1:])),
                n=len(rows), k=len(set(idx)))

def report(mine, ref=None, stopping=False):
    m = stats(os.path.join(out, mine))
    cols = m['hdr'].split(',')
    print(f"\n== {mine}")
    print(f"  data rows {m['n']:,} | clusters {m['k']} | header occurrences {m['hdr_count']} "
          f"| cluster-index restarts {m['restarts']}")
    v = {c: [float(r[i]) for r in m['rows']] for i, c in enumerate(cols)}
    lon_ok = all(-15.0 <= x <= -13.8 for x in v['Longitude'])
    lat_ok = all(8.0 <= x <= 9.0 for x in v['Latitude'])
    cog_ok = all(0 <= x <= 360 for x in v['COG'])
    print(f"  lon in [-15,-13.8]: {lon_ok}  lat in [8,9]: {lat_ok}  COG in [0,360]: {cog_ok}")
    if 'MedianDistance' not in cols:  # SOG filter applies to cluster point files
        sog_ok = all(x <= 0.5 for x in v['SOG']) if stopping else all(x > 0.5 for x in v['SOG'])
        print(f"  SOG {'<= 0.5' if stopping else '> 0.5'} for every point: {sog_ok} "
              f"(min {min(v['SOG'])}, max {max(v['SOG'])})")
    if ref:
        r = stats(os.path.join(src, ref))
        same = m['norm'] == r['norm']
        print(f"  vs {ref}: byte-identical (EOL-normalised) = {same}")
        if not same and m['n'] == r['n']:
            nd = sum(a != b for a, b in zip(m['lines'], r['lines']))
            print(f"    differing lines: {nd} of {m['n']}")
            for i, c in enumerate(cols):
                d = max(abs(float(a[i]) - float(b[i])) for a, b in zip(m['rows'], r['rows']))
                print(f"    max |diff| {c:15s} = {d:.3e}")
        elif not same:
            print(f"    row counts differ: {m['n']} vs {r['n']}")

report('out_120000_moving_movingclusters.csv', 'test_out_moving_clusters.csv')
report('out_120000_moving_gv.csv', 'test_out_gv.csv')
report('out_70000_moving_movingclusters.csv', 'test_out_moving_clusters.csv')
report('out_70000_moving_gv.csv', 'test_out_gv.csv')
report('out_70000_stopping_stoppingclusters.csv', 'test_out_stoppingclusters.csv', stopping=True)
