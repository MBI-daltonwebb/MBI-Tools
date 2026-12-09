# -*- coding: utf-8 -*-
"""Which room an element sits in, with rooms extended up, down and out (the way
dRofus extends rooms and spaces), so elements above the ceiling, below the floor
line or inside a wall still find their room. Pure Python, unit-tested; cobiedata
supplies the room outlines and the element's point.

A zone is a room's plan outline (one or more loops of (x, y) points, as Revit
gives its boundary: outer loop and any islands) and its height range (zmin, zmax).
All in feet, in one coordinate system (the room's model).

match() tries, in order:
1. INSIDE: in the outline and within the real height range.
2. EXTENDED: in the outline, within the range grown by `top` above and `bottom`
   below. Closest by height wins. Floors stop the growth: where another room is
   stacked above or below at that point, a room grows up only to `bottom` under
   the upper room's floor line, and down only to the lower room's top, so stacked
   rooms never overlap (the floor slab belongs to the room on it).
3. EXTENDED: outside every outline but within `side` of one (e.g. in a wall),
   within the grown height range. Nearest outline wins. Two rooms nearly equally
   close (a wall between them) is AMBIGUOUS: no room is chosen.
"""
INSIDE = u"inside"
EXTENDED = u"extended"
AMBIGUOUS = u"ambiguous"
NONE = u"none"

# Two rooms closer than this to each other's distance count as a tie (feet).
TIE = 0.05


class Zone(object):
    def __init__(self, info, loops, zmin, zmax):
        self.info = info          # whatever the caller wants back (e.g. guid/number/name)
        self.loops = [list(l) for l in loops if len(l) >= 3]
        self.zmin = zmin
        self.zmax = zmax
        xs = [p[0] for l in self.loops for p in l] or [0.0]
        ys = [p[1] for l in self.loops for p in l] or [0.0]
        self.bounds = (min(xs), min(ys), max(xs), max(ys))

    def contains(self, x, y):
        b = self.bounds
        return b[0] <= x <= b[2] and b[1] <= y <= b[3] and in_outline(x, y, self.loops)


def in_outline(x, y, loops):
    """Even-odd rule over all loops, so islands are holes."""
    inside = False
    for loop in loops:
        n = len(loop)
        j = n - 1
        for i in range(n):
            xi, yi = loop[i]
            xj, yj = loop[j]
            if (yi > y) != (yj > y):
                xcross = (xj - xi) * (y - yi) / float(yj - yi) + xi
                if x < xcross:
                    inside = not inside
            j = i
    return inside


def _seg_dist(x, y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    if length2 == 0:
        t = 0.0
    else:
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
    px, py = ax + t * dx, ay + t * dy
    return ((x - px) ** 2 + (y - py) ** 2) ** 0.5


def outline_distance(x, y, loops):
    """Shortest plan distance from the point to any edge of the outline."""
    best = None
    for loop in loops:
        n = len(loop)
        for i in range(n):
            d = _seg_dist(x, y, loop[i - 1], loop[i])
            if best is None or d < best:
                best = d
    return best


def _height_gap(z, zone):
    """0 inside the real range, else how far above or below it."""
    if z < zone.zmin:
        return zone.zmin - z
    if z > zone.zmax:
        return z - zone.zmax
    return 0.0


def limits(zone, stacked, top, bottom):
    """A room's grown height range at one plan point. stacked: the other rooms
    whose outline holds the same point."""
    lo, hi = zone.zmin - bottom, zone.zmax + top
    for zn in stacked:
        if zn is zone:
            continue
        if zn.zmin >= zone.zmax:      # a room above: stop under its floor line
            hi = min(hi, zn.zmin - bottom)
        elif zn.zmax <= zone.zmin:    # a room below: stop at its top
            lo = max(lo, zn.zmax)
    return min(lo, zone.zmin), max(hi, zone.zmax)


def match(zones, point, top=0.0, bottom=0.0, side=0.0):
    """(zone or None, INSIDE / EXTENDED / AMBIGUOUS / NONE, detail text)."""
    x, y, z = point
    reach = [zn for zn in zones if zn.zmin - bottom <= z <= zn.zmax + top]
    here = [zn for zn in zones if zn.contains(x, y)]
    inside = []
    for zn in here:
        lo, hi = limits(zn, here, top, bottom)
        if lo <= z <= hi:
            inside.append(zn)
    if inside:
        inside.sort(key=lambda zn: _height_gap(z, zn))
        best = inside[0]
        gap = _height_gap(z, best)
        if gap == 0:
            return best, INSIDE, u""
        where = u"above" if z > best.zmax else u"below"
        return best, EXTENDED, u"{0:.2f} ft {1} the room".format(gap, where)
    if side <= 0:
        return None, NONE, u""
    near = []
    for zn in reach:
        d = outline_distance(x, y, zn.loops)
        if d is not None and d <= side:
            near.append((d, zn))
    if not near:
        return None, NONE, u""
    near.sort(key=lambda t: t[0])
    if len(near) > 1 and near[1][0] - near[0][0] < TIE:
        return None, AMBIGUOUS, u"{0:.2f} ft from two rooms".format(near[0][0])
    d, best = near[0]
    return best, EXTENDED, u"{0:.2f} ft outside the room outline".format(d)


def first_match(zones, points, top=0.0, bottom=0.0, side=0.0):
    """Try each point (e.g. insertion point, then bounding-box center); the
    first INSIDE wins, else the first EXTENDED, else the first AMBIGUOUS."""
    found = []
    for p in points:
        res = match(zones, p, top, bottom, side)
        if res[1] == INSIDE:
            return res
        found.append(res)
    for kind in (EXTENDED, AMBIGUOUS):
        for res in found:
            if res[1] == kind:
                return res
    return None, NONE, u""
