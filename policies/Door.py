"""Locate the handle in RGB-D, unlatch the door and hold it open."""
import numpy as np


def _basis(degrees):
    a = np.deg2rad(degrees)
    return np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])


def _clouds(r):
    brass, wood = [], []
    for view in ("top", "front", "oblique"):
        points = r.xyz(view)
        red, green, blue = r.rgb(view).astype(float).transpose(2, 0, 1)
        brass.append(points[(red > 32) & (red > green * 1.15) & (red > blue * 1.6)])
        wood.append(points[(red < 45) & (green < 40) & (blue < 38)])
    return np.concatenate(brass), np.concatenate(wood)


def _panel(wood, center, low=-35, high=55):
    # A vertical leaf appears as a long, dense line in horizontal projection.
    # Vote on its normal, then refine the dominant face with orthogonal regression.
    delta = wood - center
    xy = delta[(np.abs(delta[:, 2]) < .245) &
               (np.abs(delta[:, 0]) < .49) &
               (np.abs(delta[:, 1]) < .25), :2]
    if len(xy) < 120:
        return None
    xy = xy[::max(1, len(xy) // 6500)]
    best = 0
    for angle in np.arange(low, high, .5):
        normal = _basis(angle)[:, 1]
        rho = xy @ normal
        bins = np.bincount(np.floor((rho + .7) / .003).astype(int))
        count = np.convolve(bins, np.ones(3), mode='same')
        k = count.argmax()
        if count[k] > best:
            best = count[k]
            face = xy[np.abs(rho - ((k + .5) * .003 - .7)) < .0045]
    if best < 60 or np.ptp(face[:, 0]) < .08:
        return None
    axis = np.linalg.eigh(np.cov(face.T))[1][:, -1]
    yaw = np.rad2deg(np.arctan2(axis[1], axis[0]))
    return float((yaw + 90) % 180 - 90)


def _lever(brass, heading):
    # The outermost brass endcap belongs to the near spindle. The flat bar
    # lies just behind it and extends toward the hinge.
    basis = _basis(heading)
    x, y = (brass[:, :2] @ basis).T
    depth = np.percentile(y, 98)
    bar = (y > depth - .046) & (y < depth - .006)
    if bar.sum() < 60:
        return None
    start = np.percentile(x[bar], 1)
    strip = bar & (x > start + .012) & (x < start + .108)
    if strip.sum() < 40:
        return None
    front, back = np.percentile(y[strip], [97, 3])
    height = np.percentile(brass[strip, 2], 87) - .020
    return np.r_[basis @ [start + .067, (front + back) / 2], height]


def run(r):
    """Use the initial panel frame for relative motion and measure opening after pulls."""
    brass, wood = _clouds(r)
    if len(brass) < 100:
        return
    center = np.median(brass, axis=0)
    heading = _panel(wood, center)
    if heading is None:
        return
    origin = _lever(brass, heading)
    if origin is None:
        return
    frame = _basis(heading)

    def row(t, dx, dy, dz, yaw=0, grip=1, tilt=16, roll=0):
        # Offsets in mm from the grasp, expressed along and normal to the leaf.
        point = origin[:2] + frame @ [dx * .001, dy * .001]
        return [t, [*point.tolist(), float(origin[2] + .001 * dz),
                    heading + 90 + yaw, grip, tilt, roll]]

    def opening():
        current = _panel(_clouds(r)[1], center, heading - 5, heading + 50)
        return None if current is None else current - heading

    def held():
        return .018 < r.arms[0]['gap'] < .060

    r.move([row(30, 1, 116, 101, 0, -1, 25)],
           'Approach above the visible lever from the near side.')
    r.move([row(22, -1, 17, 69, 0, -1, 17),
            row(18, -1, -2, 5, 0, -1, 17),
            row(16, -1, -2, -1)], 'Straddle and grasp the bar across its narrow dimension.')
    if not held():
        r.move([row(14, 0, -3, 0, 0, -1), row(16, 0, -5, -7)],
               'Reseat the fingers slightly lower after a missed grasp.')
        if not held():
            return

    r.move([row(12, -5, 21, -2, 3), row(14, -12, 42, -2, 7),
            row(26, -21, 69, -9, 11, 1, 14)],
           'Test whether an outward pull moves the panel.')
    angle = opening()
    if angle is not None and angle >= 19:
        return

    if angle is None or angle < 5:
        # Ease the outward force while depressing the lever, then pull again.
        # As the lever rotates down, follow the tip back toward its spindle.
        r.move([row(15, -2, 8, -24, 1, 1, 14, -12),
                row(21, 5, 8, -49, 1, 1, 14, -24),
                row(15, 14, 11, -64, 1, 1, 14, -27),
                row(18, 6, 40, -62, 5, 1, 14, -24)],
               'The first pull showed little opening. Rotate the lever down and retry.')
        angle = opening()
        if angle is None or angle < 5:
            r.move([row(19, 22, 16, -82, 2, 1, 12, -22),
                    row(24, 10, 58, -78, 8, 1, 12, -19)],
                   'Follow the descending lever and check panel motion.')
            angle = opening()
        if angle is None or angle < 5:
            r.move([row(20, 34, 29, -93, 2, 1, 11, -20),
                    row(30, 25, 80, -94, 10, 1, 11, -17)],
                   'Press the lever farther toward vertical and pull outward.')
            angle = opening()
        if angle is not None and angle >= 19:
            return

    # Continue about the hinge at the observed grasp height. Avoid releasing
    # the handle because the panel may swing back when unloaded.
    if held():
        u, v = frame.T @ (np.array(r.arms[0]['xyz'][:2]) - origin[:2]) * 1000
        dz = float(np.clip(1000 * (r.arms[0]['xyz'][2] - origin[2]), -95, 4))
        start = angle if angle is not None else 8
        roll = -14 if dz < -40 else 0
        # Include the observed compliance from the small initial pull.
        radius = .345 + u * .001
        path = []
        for k, a in enumerate(np.linspace(start, 26, 4)[1:]):
            offset = .105 + v * .001
            du, dv = (_basis(a - start) - np.eye(2)) @ [radius, offset]
            path.append(row([14, 15, 22][k], u + du * 1000, v + dv * 1000 + 5,
                            dz, float(a), 1, 12, roll + (3 * k if roll else 0)))
        r.move(path, 'Trace an arc toward the hinge and maintain the grasp.')
        angle = opening()
        if angle is not None and angle >= 18.5:
            return

    if held():
        hand = np.array(r.arms[0]['xyz'])
        normal = _basis(heading + (angle or 0))[:, 1]
        hand[:2] += normal * .045
        r.move([[32, [*hand.tolist(), heading + (angle or 0) + 97, 1, 13, -5]]],
               'Pull along the newly measured panel normal and hold.')
        angle = opening()
        if angle is not None and angle >= 18.5:
            return

    # If contact was lost, move clear of the camera before re-localizing.
    if r.t > 425:
        return
    xyz = np.array(r.arms[0]['xyz'])
    xyz[2] = origin[2] + .088
    r.move([[20, [*xyz.tolist(), heading + 105, -1, 13, 0]],
            row(22, -80, 260, 90, 12, -1, 0)],
           'Clear the handle for a fresh depth estimate.')
    brass, wood = _clouds(r)
    now = _panel(wood, center)
    if now is None or now - heading >= 18.5 or len(brass) < 100:
        return
    origin = _lever(brass, now)
    if origin is None:
        return
    remaining = max(10, 25 - (now - heading))
    heading, frame = now, _basis(now)
    r.move([row(22, 0, 18, 62, 0, -1, 17), row(17, 0, -3, 3, 0, -1, 17),
            row(14, 0, -3, -2)], 'Regrasp at the newly observed lever location.')
    if held():
        path = []
        for k, a in enumerate(np.linspace(0, remaining, 4)[1:]):
            dx, dy = (_basis(a) - np.eye(2)) @ [330, 125]
            path.append(row([15, 15, 23][k], dx, dy + 5, -2, float(a)))
        r.move(path, 'Pull through the remaining arc and keep the door open.')
