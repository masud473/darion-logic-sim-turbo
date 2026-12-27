"""Finds right-angle paths for wires. Plain numbers only, no Qt."""
from collections import defaultdict
import core.grid as GRID

Point = tuple[float, float]
Rect = tuple[float, float, float, float]    # left, top, right, bottom
Leg = tuple[bool, float, float, float]

BEND = 2*GRID.SIZE    # A corner costs as much as this much extra length
BAD = 100_000         # Turning back on itself, or crossing one of its own two gates
OVERLAP = 200         # Lying on top of another wire
TOUCH = 40            # A corner on another wire
BEHIND = 300          # Running behind a gate
LANES = 4             # How many lines to try on each side


def _direction(a: Point, b: Point) -> Point:
    return ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))

def _crosses(a: Point, b: Point, rect: Rect) -> bool:
    """Running along the edge doesn't count"""
    return (max(a[0], b[0]) > rect[0] + 1 and min(a[0], b[0]) < rect[2] - 1 and
            max(a[1], b[1]) > rect[1] + 1 and min(a[1], b[1]) < rect[3] - 1)

def _tidy(points: list[Point]) -> list[Point]:
    """Drops repeated points and points in the middle of a straight line"""
    out: list[Point] = []
    for p in points:
        if out and p == out[-1]: continue
        if len(out) > 1 and _direction(out[-2], out[-1]) == _direction(out[-1], p): out.pop()
        out.append(p)
    return out

def _legs(points: list[Point]) -> list[Leg]:
    """Each straight piece as (is it vertical, line it lies on, from, to)"""
    return [
        (True, a[0], min(a[1], b[1]), max(a[1], b[1])) if a[0] == b[0] else
        (False, a[1], min(a[0], b[0]), max(a[0], b[0]))
        for a, b in zip(points, points[1:])
    ]

class LineMap:
    """Which lines on the canvas are taken, and by which wire"""
    def __init__(self):
        self._lines: dict[tuple[bool, float], list[tuple[float, float, object]]] = defaultdict(list)
        self._owned: dict[object, set[Leg]] = {}

    def put(self, owner, paths: list[list[Point]]):
        self.discard(owner)
        self._owned[owner] = legs = {leg for path in paths for leg in _legs(path)}
        for vertical, line, lo, hi in legs: self._lines[vertical, line].append((lo, hi, owner))

    def discard(self, owner):
        for vertical, line, lo, hi in self._owned.pop(owner, ()):
            self._lines[vertical, line].remove((lo, hi, owner))
            if not self._lines[vertical, line]: del self._lines[vertical, line]

    def shared(self, leg: Leg, owner) -> float:
        """Length of a piece that lies on top of other wires"""
        vertical, line, lo, hi = leg
        return sum(
            max(0, min(hi, hi2) - max(lo, lo2))
            for lo2, hi2, other in self._lines.get((vertical, line), ()) if other is not owner
        )

    def touches(self, p: Point, owner) -> bool:
        """Is a corner on another wire? It would look like a connection"""
        return any(
            lo <= at <= hi and other is not owner
            for key, at in (((True, p[0]), p[1]), ((False, p[1]), p[0]))
            for lo, hi, other in self._lines.get(key, ())
        )


def _shape_cost(points: list[Point]) -> float:
    """Length and corners only"""
    cost, last, before = BEND*(len(points) - 2), 0, None
    for a, b in zip(points, points[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        last = abs(dx) + abs(dy)
        cost += last
        if before is None: cost -= 0.01*last
        elif dx*before[0] < 0 or dy*before[1] < 0: cost += BAD    # Turns back on itself
        before = dx, dy
    # Turn late: branches share one line for longer, and don't run along a row of gates
    return cost + 0.5*last

def _cost(points: list[Point], rects: list[Rect]) -> float:
    """The price of a path. The cheapest one wins"""
    return _shape_cost(points) + BAD*sum(_crosses(a, b, rect) for a, b in zip(points, points[1:]) for rect in rects)

def route(p1: Point, d1: Point, p2: Point, d2: Point, rects: list[Rect]) -> list[Point]:
    """Path from an output at `p1` to an input at `p2`, looking only at its own two gates.
    `d1`, `d2`: the way each pin faces, (0, 0) for a free end. `rects`: the gates of the two pins"""
    if p1 == p2: return [p1]
    out, into = _stubs(p1, d1, p2, d2)
    xs, ys = _middles(p1, d1, p2, d2, out, into, rects)
    paths  = [_via_x(p1, d1, p2, d2, out, into, x) for x in sorted(xs)]
    paths += [_via_y(p1, d1, p2, d2, out, into, y) for y in sorted(ys)]
    return min(paths, key=lambda path: _cost(path, rects))

def shifted(old_ends: tuple, path: list[Point], ends: tuple) -> list[Point] | None:
    """The same path moved along, if both ends and their gates moved by the same amount"""
    dx, dy = ends[0][0] - old_ends[0][0], ends[0][1] - old_ends[0][1]
    for old, new in zip(old_ends, ends):
        if old is None or new is None:
            if old is not new: return None
        elif len(old) == 4:
            if new != (old[0] + dx, old[1] + dy, old[2] + dx, old[3] + dy): return None
    if ends[3] != (old_ends[3][0] + dx, old_ends[3][1] + dy): return None
    if (ends[1], ends[4]) != (old_ends[1], old_ends[4]): return None
    return [(x + dx, y + dy) for x, y in path]

def overlaps(path: list[Point], lines: LineMap, owner) -> bool:
    return any(lines.shared(leg, owner) for leg in _legs(path))

def route_beside(p1: Point, d1: Point, p2: Point, d2: Point, rects: list[Rect],
                 lines: LineMap, owner, siblings: list[list[Point]], gates: list[Rect]) -> list[Point]:
    """Like `route()`, but moves over to a free line where other wires already are.
    `siblings`: paths of the same wire, fine to share. `gates`: all gates nearby, better not to run behind"""
    if p1 == p2: return [p1]
    # Only gates around the two pins matter. A little wider, so wires don't run along their edges either
    far, near = 8*GRID.SIZE, GRID.SIZE/2
    left, right = min(p1[0], p2[0]) - far, max(p1[0], p2[0]) + far
    top, bottom = min(p1[1], p2[1]) - far, max(p1[1], p2[1]) + far
    gates = [g for g in gates if g[0] < right and g[2] > left and g[1] < bottom and g[3] > top]
    wide_gates = [(g[0] - near, g[1] - near, g[2] + near, g[3] + near) for g in gates]
    own = LineMap()
    own.put(owner, siblings)

    # The same straight pieces and corners come back in many paths, so remember their price
    seen: set[tuple[Point, ...]] = set()
    leg_prices: dict[Leg, float] = {}
    discounts: dict[Leg, float] = {}
    corner_prices: dict[Point, float] = {}
    gates_on: dict[tuple[bool, float], list[tuple[float, float]]] = {}    # line -> where gates cover it

    def leg_price(leg: Leg) -> float:
        vertical, line, lo, hi = leg
        if (vertical, line) not in gates_on:
            gates_on[vertical, line] = [
                (g[1] + 1, g[3] - 1) if vertical else (g[0] + 1, g[2] - 1) for g in wide_gates
                if (g[0] + 1 < line < g[2] - 1 if vertical else g[1] + 1 < line < g[3] - 1)
            ]
        a, b = ((line, lo), (line, hi)) if vertical else ((lo, line), (hi, line))
        price = BAD*sum(_crosses(a, b, rect) for rect in rects)
        price += BEHIND*sum(hi > start and lo < end for start, end in gates_on[vertical, line])
        shared = lines.shared(leg, owner)
        return price + OVERLAP + 10*shared if shared else price

    def full_cost(path: list[Point], limit: float) -> float:
        cost = _shape_cost(path)
        legs = _legs(path)
        if cost - 0.7*sum(leg[3] - leg[2] for leg in legs) >= limit: return limit    # Too long even with full discount
        for leg in legs:
            if leg not in discounts: discounts[leg] = 0.7*min(own.shared(leg, None), leg[3] - leg[2])
            cost -= discounts[leg]
        # Everything below only adds to it, so stop as soon as it can't win any more
        for leg in legs:
            if cost >= limit: return cost
            if leg not in leg_prices: leg_prices[leg] = leg_price(leg)
            cost += leg_prices[leg]
        for p in path[1:-1]:
            if cost >= limit: return cost
            if p not in corner_prices: corner_prices[p] = TOUCH*lines.touches(p, owner)
            cost += corner_prices[p]
        return cost

    best, best_cost = [p1, p2], float('inf')
    def attempt(path: list[Point]) -> bool:
        nonlocal best, best_cost
        if tuple(path) in seen: return False
        seen.add(tuple(path))
        cost = full_cost(path, best_cost)
        if cost >= best_cost: return False
        best, best_cost = path, cost
        return True

    out, into = _stubs(p1, d1, p2, d2)
    xs, ys = _middles(p1, d1, p2, d2, out, into, rects)
    steps = [k*GRID.SIZE for k in range(-LANES, LANES + 1)]
    for x in sorted({x + step for x in xs for step in steps}): attempt(_via_x(p1, d1, p2, d2, out, into, x))

    # Three lines to choose here. Trying all combinations is slow, so improve one part at a time
    # The free space above and below other gates is worth a try too
    y_choices = {y + step for y in ys for step in steps}
    y_choices |= {y for g in gates for y in (g[1] - 2*GRID.SIZE, g[1] - GRID.SIZE, g[3] + GRID.SIZE, g[3] + 2*GRID.SIZE)}
    y_choices = sorted(y_choices)
    stub_choices = [(out, into)]
    if (out, into) == (GRID.SIZE, 2*GRID.SIZE):
        stub_choices = [(out + i*GRID.SIZE, into + j*GRID.SIZE) for i in range(LANES) for j in range(LANES)]
    stubs, y = (out, into), None
    for _ in range(2):
        for choice in y_choices:
            if attempt(_via_y(p1, d1, p2, d2, *stubs, choice)): y = choice
        if y is None: y = min(y_choices, key=lambda c: full_cost(_via_y(p1, d1, p2, d2, *stubs, c), float('inf')))
        for choice in stub_choices:
            if attempt(_via_y(p1, d1, p2, d2, *choice, y)): stubs = choice
    return best


def _stubs(p1: Point, d1: Point, p2: Point, d2: Point) -> tuple[float, float]:
    """Length of the straight piece out of each pin. It is longer at the input, because the first grid
    step belongs to the gate when clicking, and each branch needs a part of its own to click on"""
    out, into = GRID.SIZE, 2*GRID.SIZE
    if (d1[0], d1[1]) == (-d2[0], -d2[1]):
        gap = (p2[0] - p1[0])*d1[0] + (p2[1] - p1[1])*d1[1]
        if 0 < gap < out + into:    # The pins face each other up close
            out  = min(out, gap/2)
            into = gap - out
    return out, into

def _middles(p1: Point, d1: Point, p2: Point, d2: Point, out: float, into: float, rects: list[Rect]):
    """Where the vertical or horizontal line between the two could go, also around the gates"""
    a = (p1[0] + d1[0]*out, p1[1] + d1[1]*out)
    b = (p2[0] + d2[0]*into, p2[1] + d2[1]*into)
    middle = GRID.snapT(((a[0] + b[0])/2, (a[1] + b[1])/2))
    xs = {a[0], b[0], middle[0]}
    ys = {a[1], b[1], middle[1]}
    for left, top, right, bottom in rects:
        xs |= {left - GRID.SIZE, right + GRID.SIZE}
        ys |= {top - GRID.SIZE, bottom + GRID.SIZE}
    return xs, ys

def _via_x(p1: Point, d1: Point, p2: Point, d2: Point, out: float, into: float, x: float) -> list[Point]:
    a = (p1[0] + d1[0]*out, p1[1] + d1[1]*out)
    b = (p2[0] + d2[0]*into, p2[1] + d2[1]*into)
    return _tidy([p1, a, (x, a[1]), (x, b[1]), b, p2])

def _via_y(p1: Point, d1: Point, p2: Point, d2: Point, out: float, into: float, y: float) -> list[Point]:
    a = (p1[0] + d1[0]*out, p1[1] + d1[1]*out)
    b = (p2[0] + d2[0]*into, p2[1] + d2[1]*into)
    return _tidy([p1, a, (a[0], y), (b[0], y), b, p2])

def junctions(paths: list[list[Point]]) -> list[Point]:
    """Points where the paths of one wire split"""
    corners = {p for path in paths for p in path}
    on_x, on_y = defaultdict(list), defaultdict(list)
    for x, y in corners:
        on_x[x].append(y)
        on_y[y].append(x)

    # Cut every leg at the corners lying on it, then count the pieces that meet in a point
    pieces = set()
    for a, b in {leg for path in paths for leg in zip(path, path[1:])}:
        if a[0] == b[0]:
            lo, hi = sorted((a[1], b[1]))
            stops = [(a[0], y) for y in sorted(on_x[a[0]]) if lo <= y <= hi]
        else:
            lo, hi = sorted((a[0], b[0]))
            stops = [(x, a[1]) for x in sorted(on_y[a[1]]) if lo <= x <= hi]
        pieces.update(zip(stops, stops[1:]))
    count = defaultdict(int)
    for a, b in pieces:
        count[a] += 1
        count[b] += 1
    return [p for p, n in count.items() if n > 2]
