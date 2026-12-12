"""Visual transfer of a wooden-handled hammer between two downward grippers."""

import cv2
import numpy as np


def _cloud(r):
    # Thin color boundaries are unreliable at foreground depth discontinuities.
    world, colors = [], []
    for view in ("front", "top", "oblique"):
        xyz = r.xyz(view)
        x, y, z = xyz.transpose(2, 0, 1)
        region = (abs(x) < .4) & (abs(y) < .73) & (z > .62) & (z < 1.23)
        world.append(xyz[region])
        colors.append(r.rgb(view)[region])
    p = np.concatenate(world)
    red, green, blue = np.concatenate(colors).astype(float).T
    wood = (red - blue > 25) & (red - green > 8) & (green > blue + 6)
    steel = (green > red + 2) & (blue >= red) & (blue < green + 5)
    return p, wood, steel


def _table(p):
    # Modal surface height on the side occupied by the giver.
    plane = p[(p[:, 1] < -.14) & (p[:, 2] < .95), 2]
    if len(plane) < 100:
        return None
    return np.bincount(np.rint(1000 * plane).astype(int)).argmax() / 1000


def _shaft(p, wood, steel, table):
    above = (p[:, 2] > table + .003) & (p[:, 2] < table + .068)
    w = p[above & wood]
    if len(w) < 40:
        return None
    # Fit the plane of the broad top face, avoiding perspective bias from sides.
    top = np.quantile(w[:, 2], .95)
    face = w[w[:, 2] > top - .002, :2]
    if len(face) < 40:
        face = w[:, :2]
    box = cv2.boxPoints(cv2.minAreaRect(face.astype(np.float32)))
    edges = np.diff(box, axis=0)
    d = edges[np.argmax(np.linalg.norm(edges, axis=1))]
    d = d / max(np.linalg.norm(d), 1e-6)
    if d[1] < 0:
        d = -d
    cross = np.array([d[1], -d[0]])
    t = w[:, :2] @ d
    side = face @ cross
    lo, hi = np.quantile(t, [.001, .999])
    low_side, high_side = np.quantile(side, [.003, .997])
    center = .5 * (low_side + high_side)
    if hi - lo < .055 or high_side - low_side > .065:
        return None

    # The transverse steel head can be partly out of view. Determine which
    # end it occupies from its continuation beyond the fitted wood rectangle.
    m = p[above & steel, :2]
    axial, lateral = m @ d, abs(m @ cross - center)
    head_lo = np.count_nonzero((axial < lo + .004) & (axial > lo - .065) & (lateral < .085))
    head_hi = np.count_nonzero((axial > hi - .004) & (axial < hi + .065) & (lateral < .085))
    # If possible put the giver near the heavier end. For a reversed shaft
    # take the lower end instead to avoid a full wrist turn during transport.
    if max(head_hi, head_lo) < 10:
        # The table can extend beyond all three fields of view. Use only
        # visible wood for the first grasp, then refit once it is airborne.
        inset = .020
    elif head_lo >= head_hi:
        inset = .031
    else:
        inset = .023
    grip = min(lo + inset, hi - .032)
    xy = grip * d + center * cross
    yaw = np.degrees(np.arctan2(cross[1], cross[0]))
    height = np.clip(top - table, .023, .052)
    return xy.astype(float), float(yaw), float(height), float(hi - grip)


def _receiver(r, anchor, height, reach):
    p, wood, _ = _cloud(r)
    dx, dy, dz = (p - anchor).T
    visible = wood & (dy > .035) & (dy < .26) & (abs(dx) < .055) & (abs(dz) < .068)
    q = p[visible]
    if len(q) >= 30:
        reach = np.quantile(q[:, 1], .993) - anchor[1]
    offset = np.clip(reach - .045, .092, .100)
    y = anchor[1] + offset
    part = q[abs(q[:, 1] - y) < .017]
    if len(part) < 15:
        return [anchor[0], y, anchor[2], 0.]
    # Estimate both lateral edges when visible. One side may be occluded.
    left, right = np.quantile(part[:, 0], [.015, .985])
    if right - left > .65 * height:
        x = .5 * (left + right)
    else:
        x = anchor[0]
    z = np.quantile(part[:, 2], .96) - height / 2
    return [float(x), float(y), float(np.clip(z, anchor[2] - .046, anchor[2] + .046)), 0.]


def run(r):
    p, wood, steel = _cloud(r)
    table = _table(p)
    if table is None:
        return
    grasp = _shaft(p, wood, steel, table)
    if grasp is None:
        r.move([[30, [0, -.235, table + .25, 0, -1], None]],
               "Clear the giver from the tabletop view to locate the handle.")
        grasp = _shaft(*_cloud(r), table)
    if grasp is None:
        return
    xy, yaw, height, reach = grasp
    z = table + height / 2
    pickup = np.array([*xy, z, yaw])
    wait = [0., .235, table + .215, 0., -1]
    r.move([[34, [*xy, table + .11, yaw, -1], wait],
            [21, [*xy, z + .034, yaw, -1], None]],
           "Align the open giver across the lower end of the measured shaft.")
    error = pickup[:2] - np.array(r.arms[0]["xyz"][:2])
    if np.linalg.norm(error) > .011:
        r.move([[16, [*xy, z + .034, yaw, -1], None]],
               "Let the wrist settle above the shaft after the lateral approach.")
    r.move([[17, [*xy, z + .002, yaw, -1], None],
            [18, [*pickup, 1], None]],
           "Lower to the wood midline and close arm 0.")
    if r.arms[0]["gap"] < .011:
        # Reacquire the shaft in case contact displaced it on the table.
        r.move([[14, [*xy, z + .065, yaw, -1], None]],
               "The giver closed empty. Reopen and measure the shaft again.")
        grasp = _shaft(*_cloud(r), table)
        if grasp is None:
            return
        xy, yaw, height, reach = grasp
        z = table + height / 2
        pickup = np.array([*xy, z, yaw])
        r.move([[26, [*xy, z + .06, yaw, -1], None],
                [20, [*xy, z + .002, yaw, -1], None],
                [18, [*pickup, 1], None]],
               "Retry the grasp across the newly measured axis.")
        if r.arms[0]["gap"] < .011:
            return

    r.move([[8, [*xy, z + .023, yaw, 1], None],
            [14, [*xy, z + .060, yaw, 1], None]],
           "Raise the giver clear of the tabletop and check the grip.")
    if r.arms[0]["gap"] < .011:
        return
    # Fixed rendezvous in the shared workspace. Ramp translation and yaw to
    # limit inertial loading while the hammer is supported by a single grip.
    start = pickup.copy()
    start[2] += .060
    meet = np.array([0., -.055, table + .190, 0.])
    count = int(np.clip(np.ceil(max(np.linalg.norm(meet[:2] - xy) / .048,
                                    abs(yaw) / 9.0)), 6, 15))
    rows = []
    for i in range(1, count + 1):
        f = i / count
        pose = start + f * (meet - start)
        pose[2] = start[2] + min(1., 2.1 * f) * (meet[2] - start[2])
        receiver = [0., .235 - .157 * max(0., 2 * f - 1),
                    table + .276, 0., -1]
        rows.append([10 if i < count else 26, [*pose, 1], receiver])
    r.move(rows, "Bring the shaft toward arm 1 and align it with the handoff direction.")
    if r.arms[0]["gap"] < .011:
        return
    anchor = np.array(r.arms[0]["xyz"])
    pose = _receiver(r, anchor, height, reach)
    r.move([[13, [*meet, 1], [pose[0], pose[1], pose[2] + .044, 0., -1]],
            [19, None, [*pose, -1]],
            [18, None, [*pose, 1]]],
           "Straddle the visible free section and close arm 1 while arm 0 holds.")
    if r.arms[1]["gap"] < .011:
        return
    r.move([[14, [*meet, -1], None],
            [12, [0., -.060, table + .23, 0., -1], None],
            [14, [0., -.088, table + .273, 0., -1], None],
            [20, [0., -.184, table + .279, 0., -1], None],
            [15, None, None]],
           "Release arm 0, withdraw above the hammer and hold the receiver steady.")
