"""Lift a red cube with a vertical, face-aligned parallel grasp."""

import cv2
import numpy as np


def _measure(r, view):
    red, green, blue = r.rgb(view).astype(np.float32).transpose(2, 0, 1)
    mask = (red > 35) & (red > 1.6 * green) & (red > 1.5 * blue)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if n <= 1:
        return None
    label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    if stats[label, cv2.CC_STAT_AREA] < 40:
        return None

    # Mask boundaries can include depth samples from the background.
    xyz = r.xyz(view)
    blob = labels == label
    cloud = xyz[blob]
    cloud = cloud[np.isfinite(cloud).all(axis=1)]
    if len(cloud) < 40:
        return None
    cloud = cloud[np.linalg.norm(cloud - np.median(cloud, axis=0), axis=1) < 0.070]
    if len(cloud) < 40:
        return None
    center, sides, angle = cv2.minAreaRect(cloud[:, :2].astype(np.float32).copy())
    width = float(np.mean(sides))
    quality = min(sides) / max(max(sides), 1e-6)
    if quality < 0.76 or not 0.023 < width < 0.067:
        return None

    # Find the local support plane. The cube can still be falling on frame zero.
    upper = np.percentile(cloud[:, 2], 97)
    ring = cv2.dilate(blob.astype(np.uint8), np.ones((29, 29), np.uint8))
    around = xyz[(ring > 0) & ~blob]
    z = around[:, 2]
    radius = np.linalg.norm(around[:, :2] - center, axis=1)
    local = (radius > 0.85 * width) & (radius < 0.135)
    z = z[local & (z > upper - width - 0.030) & (z < upper - 0.58 * width)]
    if len(z) < 50:
        return None
    table = float(np.median(z))
    if np.count_nonzero(np.abs(z - table) < 0.0015) < 50:
        return None
    yaw = (float(angle) - 45) % 90 + 45
    return quality, center, width, yaw, table


def _locate(r):
    top = _measure(r, 'top')
    if top and top[0] > 0.94:
        return top
    views = [top, _measure(r, 'front'), _measure(r, 'oblique')]
    return max((v for v in views if v), key=lambda v: v[0], default=None)


def run(r):
    """Reacquire the cube after a missed or lost grasp."""
    for attempt in range(3):
        if r.t > 425:
            return
        target = _locate(r)
        if target is None:
            x, y, z = map(float, r.arms[0]['xyz'])
            r.move([[24, [x, y + (0.12 if y <= 0 else -0.12), z, 90, -1]]],
                   'No clear cube outline. Move the open hand aside for a new view.')
            continue
        _, (x, y), width, yaw, table = target
        hover = table + 0.135
        r.move([[24, [x, y, hover, yaw, -1]]],
               'Align the open hand with the red square above the table.')

        # A side camera can see under the wrist after the cube has settled.
        for view in ('oblique', 'front'):
            refined = _measure(r, view)
            if refined and refined[0] > 0.93:
                _, xy, size, angle, surface = refined
                if np.linalg.norm(np.subtract(xy, (x, y))) < 0.025 and abs(surface - table) < 0.008:
                    (x, y), width, table = xy, size, surface
                    yaw += (angle - yaw + 45) % 90 - 45
                    break
        grasp = table + 0.49 * width

        def pose(z, grip):
            return [float(x), float(y), float(z), float(yaw), grip]

        r.move([[12, pose(grasp + 0.042, -1)], [13, pose(grasp, -1)],
                [16, pose(grasp, 1)]],
               'Descend with open pads and close at half the measured cube height.')

        if 0.65 * width < r.arms[0]['gap'] < 1.25 * width:
            r.move([[10, pose(grasp + dz, 1)] for dz in (0.036, 0.078, 0.118)]
                   + [[25, pose(grasp + 0.158, 1)]],
                   'The gap matches the cube. Lift in short vertical steps and hold.')
            if r.arms[0]['gap'] > 0.60 * width:
                return

        z = float(r.arms[0]['xyz'][2])
        r.move([[14, pose(z, -1)], [22, pose(max(hover, z), -1)]],
               'The gap indicates a missed grasp. Open and clear the table for another view.')
