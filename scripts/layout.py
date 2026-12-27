"""Place newcomers in open space near their neighbours. Older positions stay fixed."""
import math
from collections import defaultdict


def place(d):
    points = dict(d.get("layout", {}))
    adj = defaultdict(set)
    for e in d["links"]:
        a, b = e["from"], e["to"]
        adj[a].add(b)
        adj[b].add(a)
    clusters = defaultdict(list)
    for p in d["papers"]:
        if p["id"] in points:
            clusters[p["topic"]].append(points[p["id"]])
    pending = {p["id"]: p for p in d["papers"] if p["id"] not in points}
    if not pending:
        return points

    # A staggered lattice gives labels room and bounds the search to the occupied frontier.
    free = set()
    blocks = defaultdict(list)

    def cell(x, y):
        row = round(y / 124)
        return round(x / 164 - (row % 2) * .5), row

    def xy(i, j):
        return (i + (j % 2) * .5) * 164, j * 124

    def reserve(x, y):
        u, v = cell(x, y)
        blocks[u, v].append((x, y))
        for i in range(u - 1, u + 2):
            for j in range(v - 1, v + 2):
                a, b = xy(i, j)
                if math.hypot(a-x, b-y) < 110:
                    free.discard((a, b))
                elif all(math.hypot(a-c, b-f) >= 110 for m in range(i-1, i+2)
                         for n in range(j-1, j+2) for c, f in blocks.get((m, n), [])):
                    free.add((a, b))

    for pos in points.values():
        reserve(*pos)
    if not points:
        free.add((0, 0))

    while pending:
        def priority(k):
            known = len(adj[k] & points.keys())
            return (known > 0, pending[k]["importance"], known, len(adj[k]), k)

        key = max(pending, key=priority)
        p = pending.pop(key)
        nearby = [points[k] for k in sorted(adj[key]) if k in points]
        group = clusters[p["topic"]]
        gx, gy = (sum(a)/len(group) for a in zip(*group)) if group else (0, 0)

        def cost(pos):
            x, y = pos
            central = math.hypot(x, y*1.54)
            distance = sum(math.hypot(x-u, y-v) for u, v in nearby) / max(1, len(nearby))
            topic = math.hypot(x-gx, y-gy) if group else 0
            return (central * (.20 + .045*p["importance"]) + distance + topic*.48, y, x)

        x, y = min(free, key=cost)
        points[key] = [x, y]
        group.append([x, y])
        reserve(x, y)
    return points
