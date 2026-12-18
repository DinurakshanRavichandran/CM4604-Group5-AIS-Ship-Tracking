"""Split appended DBSCANSD outputs at cluster-index drops. Usage: python -I segments.py <src_dir>"""
import sys, os
src = sys.argv[1]
for name in ('output_movingclusters.csv', 'output_gv.csv'):
    lines = open(os.path.join(src, name)).read().splitlines()
    body = lines[1:]; segs = [[]]; prev = -1
    for i, l in enumerate(body):
        c = int(l.split(',', 1)[0])
        if c < prev: segs.append([]); print(f"{name}: index drops {prev}->{c} at data row {i+1} (file line {i+2})")
        segs[-1].append(l); prev = c
    for k, s in enumerate(segs):
        ids = {int(l.split(',',1)[0]) for l in s}
        print(f"  segment {k}: {len(s)} rows, {len(ids)} clusters ({min(ids)}..{max(ids)})")
        out = f"seg{k}_{name}"
        open(out, 'w', newline='\n').write(lines[0] + '\n' + '\n'.join(s) + '\n')
