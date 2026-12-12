"""RGB-D can transfer. All distances are world-frame meters."""
import numpy as np


def _mode(z):
    bins, counts = np.unique(np.rint(z * 1000), return_counts=True)
    return float(bins[np.argmax(counts)] * .001)


def _ridges(values):
    """Dense 2-cm-wide bands in a projection of the horizontal rim surfaces."""
    counts, edges = np.histogram(values, np.arange(values.min() - .004, values.max() + .008, .004))
    hot = np.flatnonzero(counts > counts.max() * .23)
    groups = np.split(hot, np.flatnonzero(np.diff(hot) > 2) + 1)
    return [(edges[g[0]] + edges[g[-1] + 1]) / 2 for g in groups if len(g) >= 3]


def _grid(r):
    # Table support and rim are the two large horizontal planes above the room floor.
    z = r.xyz("top")[:, :, 2]
    floor = _mode(z[(z > .2) & np.isfinite(z)])
    rim = _mode(z[(z > floor + .055) & (z < floor + .105)])
    points = []
    for view in ("top", "oblique"):
        cloud = r.xyz(view)
        points.append(cloud[np.abs(cloud[:, :, 2] - rim) < .0012, :2])
    xy = np.concatenate(points)
    # A crossing at the central rib has an almost equally spaced pair of outer walls.
    xx = _ridges(xy[:, 0])
    if len(xx) < 3:
        return None
    dx, cx = min(((abs(a + c - 2*b), b) for a,b,c in zip(xx, xx[1:], xx[2:])))
    if dx > .035:
        return None
    width = min(abs(x - cx) for x in xx if x != cx)
    yy = _ridges(xy[np.abs(xy[:, 0] - cx) < width * .96, 1])
    # The two bins share a narrow seam. Find the first full-width rib above it.
    seam = [(a, b) for a,b in zip(yy, yy[1:]) if .016 < b-a < .065]
    if not seam:
        return None
    edge, low = seam[0]
    ribs = [y for y in yy if y > low + .1]
    if not ribs:
        return None
    cy = ribs[0]
    return floor, rim, np.array([cx, cy]), np.array([width, cy - low]), edge


def _can(r, rim, below):
    """Estimate the red lid center, giving preference to a clear overhead view."""
    candidates = []
    for view in ("top", "oblique", "front"):
        red, green, blue = r.rgb(view).astype(float).transpose(2, 0, 1)
        cloud = r.xyz(view)
        mask = (red > 20) & (red > 2.5 * green) & (red > 1.7 * blue)
        mask &= (cloud[:, :, 1] < below) & (np.abs(cloud[:, :, 2] - rim) <= .006)
        lid = cloud[mask, :2]
        if len(lid) < 35:
            continue
        # Reject isolated red pixels, then use the projected lid extents.
        lid = lid[np.linalg.norm(lid - np.median(lid,axis=0), axis=1) < .042]
        if len(lid) < 35:
            continue
        bounds = np.percentile(lid, [1, 99], axis=0)
        span = bounds[1] - bounds[0]
        if span.min() > .031 and span.max() < .060:
            center = bounds.mean(axis=0)
            if view == "top" and span.min() > .042:
                return center
            candidates.append(center)
    if candidates:
        return np.median(candidates,axis=0)
    return None


def _ramp(a, b, step):
    n = max(1, int(np.ceil(np.linalg.norm(np.subtract(a[:3], b[:3])) / step)))
    return [[2, p.tolist()] for p in np.linspace(a, b, n+1)[1:]]


def run(r):
    grid = _grid(r)
    if grid is None:
        x,y,z = r.arms[0]["xyz"]
        r.move([[26,[x-.09,y-.09,z+.05,90,-1]]], "Move wrist clear of bin rims.")
        grid = _grid(r)
    if grid is None:
        return
    floor, rim, cross, half, edge = grid
    source = _can(r, rim, edge)
    for attempt in range(2):
        if source is None:
            r.move([[32,[*(cross - half * [.48,.32]),rim+.13,90,-1]]],
                   "Uncover the source bin for a new view of the lid.")
            source = _can(r, rim, edge)
        if source is None:
            return

        # Close parallel to a nearby wall so an open finger can clear it.
        dy = min(edge - source[1], source[1] - (edge - 2*half[1]))
        yaw = 0 if dy < .072 else 90
        above = [*source, rim+.072, yaw, -1]
        r.move([[34,above]], "Open and align with the measured can lid.")
        error = np.asarray(r.arms[0]["xyz"][:2]) - source
        if np.linalg.norm(error) > .009:
            above[:2] = list(source - np.clip(error,-.010,.010))
            r.move([[14,above]], "Correct lateral approach error.")
        grip = [*above[:2], floor+.041, yaw, 1]
        r.move([[12,[*above[:2],rim+.010,yaw,-1]], [18,grip[:4]+[-1]], [14,grip]],
               "Descend on the lid axis and grip the cylinder.")
        if .032 < r.arms[0]["gap"] < .066:
            lift = [*above[:2], rim+.106, yaw, 1]
            r.move(_ramp(grip,lift,.015) + [[7,lift]], "Lift vertically above the rim.")
            if r.arms[0]["gap"] >= .028:
                break
            r.move([[12,lift[:4]+[-1]]], "Reopen after loss of contact during lift.")
        else:
            r.move([[12,grip[:4]+[-1]], [18,above]], "Reopen and lift after an unusual finger gap.")
        source = None
    else:
        return
    # Use the inner part of the cell for reach and keep clearance on both axes.
    target = cross + half * [.35,.36]
    mid = [target[0], cross[1]+.007, lift[2], 90, 1]
    transit = [*target, lift[2], 90, 1]
    r.move(_ramp(lift,mid,.018) + [[5,mid]] + _ramp(mid,transit,.015) + [[5,transit]],
           "Carry the can across the grid into its positive x and y cell.")
    if r.arms[0]["gap"] < .028:
        return
    drop = [*target, floor+.066, 90, 1]
    r.move(_ramp(transit,drop,.013) + [[9,drop]], "Lower toward the measured floor.")
    # The wrist can approach its extension limit. Release from the achieved pose.
    x,y,z = r.arms[0]["xyz"]
    fx,fy,fz = r.arms[0]["fingers_point"]
    tilt = np.degrees(np.arctan2(-fy,-fz))
    roll = np.degrees(np.arcsin(np.clip(-fx,-1,1)))
    retreat = [*list(cross-half*[.15,.53]),rim+.148,90,-1]
    r.move([[14,[x,y,z,90,-1,tilt,roll]], [14,[x,y,rim+.082,90,-1]], [38,retreat]],
           "Release, lift clear of the can and withdraw with open fingers.")
