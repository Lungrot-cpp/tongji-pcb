"""Read-only independent audit of generated artwork centerlines and surfaces (mm).

Run python -B audit.py [night|wave]. All coordinates are from top left.
This checks the final drawing recipe, independently of clipping and EDA DRC.
"""
from math import degrees, atan2, dist
from collections import Counter
import sys
from shapely import LineString, STRtree
from shapely.ops import nearest_points
from engine import draw


def fmt(pt):
    return '(' + ','.join(f'{v:.3f}' for v in pt) + ')'


def center(a, b):
    p, q = nearest_points(a, b)
    return fmt(((p.x+q.x)/2, (p.y+q.y)/2))


def audit(name):
    board = draw(name)
    items = board.items
    widths, turns = Counter(), Counter()
    issues, notes = [], []
    shortest, edge = 1000., 1000.
    pairs = {}
    for geom, color, group, kind, data, serial in items:
        key = f'{group} #{serial} {color}'
        if not geom.is_valid or geom.is_empty:
            issues.append(f'{key} invalid geometry')
        edge = min(edge, geom.distance(board.base.boundary))
        if not board.base.covers(geom):
            issues.append(f'{key} beyond edge')
        if kind == 'pad':
            x, y, r, inner, d = data
            if r-max(inner, d/2) < .15-1e-5:
                notes.append(f'{key} narrow annulus {fmt((x,y))}')
        if kind != 'trace':
            continue
        pts, w = data
        widths[w] += 1
        if not LineString(pts).is_simple:
            issues.append(f'{key} self-crossing {fmt(pts[0])}')
        if w < .15:
            issues.append(f'{key} thin line {w} {fmt(pts[0])}')
        heading = None
        segments = []
        length = 0
        for a, b in zip(pts, pts[1:]):
            d = dist(a, b)
            shortest = min(shortest, d)
            if d < .15:
                notes.append(f'{key} small segment {d:.3f} {fmt(a)} -> {fmt(b)}')
            ang = degrees(atan2(b[1]-a[1], b[0]-a[0]))
            if abs(ang-round(ang/45)*45) > 1e-4:
                issues.append(f'{key} slope {ang:.2f} {fmt(a)} -> {fmt(b)}')
            if heading is not None:
                turn = abs((ang-heading+180) % 360 - 180)
                turns[round(turn, 3)] += 1
                if turn > 45.001:
                    issues.append(f'{key} turn {turn:.2f} at {fmt(a)}')
            heading = ang
            segment = LineString([a,b])
            for prev, pos in segments:
                if length-pos > 2*(w+.16) and segment.distance(prev)<w+.16:
                    issues.append(f'{key} self-approach {center(segment,prev)}')
            length += d
            segments.append((segment,length))
    allgeom = [rec[0] for rec in items]
    tree = STRtree(allgeom)
    for i,j in tree.query(allgeom, predicate='dwithin', distance=1.0).T:
        if i >= j:
            continue
        a,c1,g1,t1,_,s1 = items[i]
        b,c2,g2,t2,_,s2 = items[j]
        if s1==s2 and c1==c2 and 'pad' in (t1,t2):
            continue
        code = ''.join(sorted((c1,c2)))
        gap = a.distance(b)
        pairs[code] = min(pairs.get(code, 1.),gap)
        limit = {'gg':.29,'bg':.245,'sg':.195,'gs':.195}.get(code,.18)
        if gap < limit-1.e-6:
            issues.append(f'{code} {g1} #{s1} and {g2} #{s2} gap {gap:.4f} at {center(a,b)}')
    print(f'{name}: {sum(widths.values())} paths, {sum(turns.values())} turns {dict(turns)}, '
          f'minimum segment {shortest:.4f}, minimum edge {edge:.4f}.')
    print('Minimum pairwise gaps:', {k:round(d,4) for k,d in sorted(pairs.items())})
    print(f'{len(issues)} issues and {len(notes)} review notes.')
    for s in issues[:25]+notes[:20]:
        print(s)
    return len(issues)


if __name__ == '__main__':
    sys.exit(int(sum(audit(n) for n in sys.argv[1:] or ['night', 'wave']) > 0))
