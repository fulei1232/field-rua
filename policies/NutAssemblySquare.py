"""Square nut insertion using calibrated color and depth, in meters and degrees."""
import cv2
import numpy as np


def _axis(degrees):
    a = np.deg2rad(degrees)
    return np.array([np.cos(a), np.sin(a)])


def _angle(v):
    return np.rad2deg(np.arctan2(v[1], v[0]))


def _brass(rgb):
    red, green, blue = rgb.astype(float).transpose(2, 0, 1)
    return (red > 85) & (red > 1.25 * blue) & (red > 1.08 * green)


def _level(z):
    mm, n = np.unique(np.rint(1000*z), return_counts=True)
    return mm[np.argmax(n)] / 1000.


def _surface(points, mask):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype('uint8'))
    if count <= 1:
        return None
    cloud = points[labels == 1 + np.argmax(stats[1:, -1])]
    if len(cloud) < 35:
        return None
    z = _level(cloud[:, 2])
    xy = cloud[np.abs(cloud[:, 2] - z) < .0013, :2]
    center, size, angle = cv2.minAreaRect(np.ascontiguousarray(xy, np.float32))
    if size[0] < size[1]:
        angle += 90
    return np.array(center), max(size), min(size), _axis(angle), xy, z


def _layout(r):
    p = r.xyz('top')
    a = r.rgb('top')
    z = p[:, :, 2]
    bright = (a.min(axis=2) > 185) & np.isfinite(z) & (z > 0)
    floor = _level(z[bright])
    metal = _brass(a)
    nut = _surface(p, metal & (z > floor+.009) & (z < floor+.035))
    peg = _surface(p, metal & (z > floor+.08) & (z < floor+.18))
    if nut is None or peg is None:
        return None
    c, length, width, h, xy, top = nut
    if not (.113 < length < .133 and .079 < width < .097 and .023 < peg[2] < .04):
        return None
    # The extension has fewer points than the full-width rim at the opposite end.
    along = (xy-c) @ h
    if np.sum(along > length*.32) > np.sum(along < -length*.32):
        h = -h
    hole = c - .5*(length-width)*h
    reach = length - .5*width - .016
    return hole + reach*h, h, reach, (floor+top)/2+.0005, peg


def _placement(h, reach, peg):
    yaw = (_angle(h)-90-46) % 180 + 46
    candidates = []
    for k in range(4):
        angle = _angle(peg[3]) + 90*k
        direction = _axis(angle)
        turn = (angle - _angle(h) + 180) % 360 - 180
        end = yaw + turn
        # Keep the handle on the near or lateral side and avoid wrist limits.
        if -6 <= end <= 278:
            cost = abs(turn) + 62*direction[0] + 12*direction[1] + 200*max(0., direction[0]-.45)
            candidates.append((cost, end, direction))
    _, end, direction = min(candidates, key=lambda v: v[0])
    return yaw, end, direction, peg[0]+reach*direction


def _drift(r, direction, reach):
    """Estimate lateral slip at hover from the outer edges of the raised ring."""
    hand = np.asarray(r.arms[0]['xyz'])
    cross = np.array([-direction[1], direction[0]])
    basis = np.column_stack([direction, cross])
    expected = hand[:2] - reach * direction
    points = []
    for view in ('oblique', 'front'):
        p = r.xyz(view)
        mask = _brass(r.rgb(view)) & (np.abs(p[:, :, 2]-hand[2]-.009) < .004)
        points.append((p[mask, :2]-expected) @ basis)
    xy = np.vstack(points)
    xy = xy[(abs(xy[:, 1]) < .055) & (abs(xy[:, 0]) < .055)]
    if len(xy) < 100:
        return np.zeros(2)
    low, high = np.percentile(xy, [.5, 99.5], axis=0)
    err = np.array([low[0]+.0435, .5*(low[1]+high[1])])
    if high[1]-low[1] < .083:
        err[1] = 0
    if np.linalg.norm(err) > .006:
        return np.zeros(2)
    return basis @ err


def run(r):
    start = np.array(r.arms[0]['xyz'])
    seen = r.xyz('top')[_brass(r.rgb('top'))]
    side = -1 if not len(seen) or np.median(seen[:, 1]) >= start[1] else 1
    for sign in (side, -side):
        clear = [start[0], start[1]+sign*.14, start[2]+.02, 90, -1]
        r.move([[29, clear]], 'Clear the overhead view and let the nut settle.')
        layout = _layout(r)
        if layout is not None:
            break
    else:
        return
    grasp, h, reach, touch, peg = layout
    yaw, end, direction, target = _placement(h, reach, peg)
    tip = peg[-1]

    def row(t, xy, z, a, grip=1):
        return [t, [float(xy[0]), float(xy[1]), float(z), float(a), grip]]

    r.move([row(15, (np.asarray(clear[:2])+grasp)/2, touch+.15, (90+yaw)/2, -1),
            row(32, grasp, touch+.11, yaw, -1),
            row(18, grasp, touch+.037, yaw, -1)],
           'Align the open pads across the measured narrow end.')
    r.move([row(10, grasp, touch+.013, yaw, -1),
            row(13, grasp, touch, yaw, -1), row(19, grasp, touch, yaw)],
           'Descend to the handle midplane and close.')
    if not .021 < r.arms[0]['gap'] < .042:
        r.move([row(14, grasp, touch, yaw, -1), row(24, grasp, tip+.04, yaw, -1)],
               'The gap is inconsistent with a handle grasp. Open and clear.')
        return
    hover = tip+.053
    lift = [row(5, grasp, z, yaw) for z in np.linspace(touch, hover, 10)[1:]]
    r.move(lift + [[8, None]], 'Lift the captured handle above the peg tip.')
    if r.arms[0]['gap'] < .02:
        return
    steps = int(np.clip(np.ceil(np.linalg.norm(grasp-target)/.021), 15, 26))
    carry = [row(4, grasp+u*(target-grasp), hover, yaw+u*(end-yaw))
             for u in np.linspace(0, 1, steps+1)[1:]]
    r.move(carry + [[15, None]], 'Carry the nut while aligning its sides with the peg.')
    target = target - _drift(r, direction, reach)
    r.move([row(15, target, tip+.037, end), row(11, target, tip+.021, end),
            row(11, target, tip+.008, end)], 'Center the opening and engage the tip.')
    r.move([row(10, target, tip+dz, end) for dz in (-.004, -.017, -.029)],
           'Guide the ring down until the peg projects above the rim.')
    r.move([row(26, target, tip-.029, end, -1),
            row(23, target, tip+.065, end, -1), [36, clear], [15, None]],
           'Release, withdraw vertically, then hold clear for a stable view.')
