"""Single-arm round nut assembly from RGB-D observations."""
import cv2
import numpy as np


def _unit(angle):
    t = np.deg2rad(angle)
    return np.array([np.cos(t), np.sin(t)])


def _ellipses(xyz, mask, holes):
    contours, hierarchy = cv2.findContours(
        mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE
    )
    for i, c in enumerate(contours):
        if len(c) < 10 or (hierarchy[0, i, 3] >= 0) != holes:
            continue
        p = xyz[c[:, 0, 1], c[:, 0, 0], :2].astype(np.float32)
        center, diameters, _ = cv2.fitEllipse(p)
        yield np.asarray(center), np.asarray(diameters)


def _bore(xyz, top, tolerance=.002):
    m = np.abs(xyz[:, :, 2] - top) < tolerance
    for center, diam in _ellipses(xyz, m, True):
        # The annulus has an approximately 66 mm octagonal bore.
        if np.all(np.abs(diam - .066) < .008):
            yield center, m


def _localize(r, table):
    xyz = r.xyz('top')
    z = xyz[:, :, 2]
    # The cylindrical peg has a neutral finish and a smaller diameter
    # than the bore. Exclude the brown square peg by chroma.
    metal = np.ptp(r.rgb('top'), axis=2) < 40
    cap = metal & (np.abs(z - table - .130) < .002)
    pegs = [(np.linalg.norm(d - .039), p) for p, d in _ellipses(xyz, cap, False)
            if np.all(np.abs(d - .039) < .006)]
    if not pegs:
        return None
    peg = min(pegs, key=lambda pair: pair[0])[1]
    for center, mask in _bore(xyz, table + .020):
        xy = xyz[mask, :2] - center
        radius = np.linalg.norm(xy, axis=1)
        # Only the handle extends past the outer vertices of the ring.
        tab = xy[(radius > .064) & (radius < .088)]
        if len(tab) < 10:
            continue
        direction = tab.mean(axis=0)
        if np.linalg.norm(direction) > .064:
            angle = np.rad2deg(np.arctan2(direction[1], direction[0]))
            return center, angle, peg
    return None


def _row(n, xy, z, yaw, grip=-1):
    return [int(n), [float(xy[0]), float(xy[1]), float(z), float(yaw), grip]]


def _rotation(angle, q7):
    # Favor an inward-facing tab for reach. Use the measured wrist angle
    # to choose a continuous rotation with margin for base motion.
    turns = np.arange(-225., 226., 5.)
    wrist = q7 - turns
    inward_error = np.abs((angle + turns) % 360 - 180)
    cost = (np.maximum(0, inward_error - 20) + .11 * np.abs(turns)
            + 3 * np.maximum(0, np.abs(wrist) - 124))
    return turns[np.argmin(cost)]


def run(r):
    """Locate, pick, reorient, visually align, release and park."""
    z = r.xyz('top')[:, :, 2]
    levels, counts = np.unique(np.round(z[z > .4], 3), return_counts=True)
    table = float(levels[counts.argmax()])
    clear = table + .26
    for side in (1, -1):
        r.move([_row(26, [-.14, side * .16], clear, 90)],
               'Clear the top view and let the nut settle.')
        found = _localize(r, table)
        if found is not None:
            break
    else:
        return

    for attempt in range(2):
        center, angle, peg = found
        offset = .070
        grip = center + offset * _unit(angle)
        yaw = angle + 90
        # Bias wrist travel toward positive yaw if the closing axis
        # is nearly perpendicular to the starting axis.
        r.move([_row(16, [-.11, .025], clear, 125),
                _row(33, grip, table + .115, yaw)],
               'Approach across the tab using its measured radial direction.')
        low = table + .011
        r.move([_row(14, grip, low + .025, yaw),
                _row(13, grip, low, yaw), _row(15, grip, low, yaw, 1)],
               'Lower onto the tab and close the fingers.')
        if .023 < r.arms[0]['gap'] < .040:
            break
        r.move([_row(12, grip, low, yaw),
                _row(21, grip, clear, yaw), _row(29, [-.14, .16], clear, 90)],
               'Unexpected gap. Reopen and reacquire the ring.')
        found = _localize(r, table)
        if found is None:
            return
    else:
        return

    high = table + .173
    r.move([_row(8, grip, low + .043, yaw, 1),
            _row(10, grip, low + .111, yaw, 1), _row(16, grip, high, yaw, 1)],
           'Lift the captured tab above peg height.')
    if r.arms[0]['gap'] < .020:
        return
    turn = _rotation(angle, np.degrees(r.arms[0]['joints'][-1]))
    goal = peg + offset * _unit(angle + turn)
    steps = min(14, int(np.ceil(max(4, np.linalg.norm(goal - grip) / .055, abs(turn) / 19))))
    rows = []
    for f in np.linspace(1 / steps, 1, steps):
        rows.append(_row(8, grip + f * (goal - grip), high, yaw + f * turn, 1))
    yaw += turn
    hover = table + .162
    rows.append(_row(19, goal, hover, yaw, 1))
    r.move(rows, 'Rotate the handle inward while carrying the bore above the peg.')

    # Check the actual hole against the registered peg center after transport.
    # A side view avoids self-occlusion by the wrist in the top camera.
    arm = r.arms[0]
    if arm['gap'] < .020:
        return
    for view in ('oblique', 'front'):
        candidates = [c for c, _ in _bore(r.xyz(view), arm['xyz'][2] + .009, .004)
                      if np.linalg.norm(c - peg) < .025]
        if candidates:
            error = peg - candidates[0]
            if np.linalg.norm(error) > .002:
                goal = goal + error
                r.move([_row(14, goal, hover, yaw, 1)],
                       'Correct the measured bore offset before descent.')
            break
    seat = table + .100
    r.move([_row(8, goal, seat + .041, yaw, 1),
            _row(8, goal, seat + .020, yaw, 1), _row(12, goal, seat, yaw, 1)],
           'Engage the peg in small vertical increments.')
    r.move([_row(18, goal, seat, yaw), _row(20, goal, table + .210, yaw),
            _row(27, [-.05, .045], table + .230, yaw),
            _row(14, [-.05, .045], table + .230, yaw)],
           'Release the nut, withdraw vertically and hold clear.')
