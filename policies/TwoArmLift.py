"""Bimanual lift using the opposed colored handles in calibrated RGB-D views."""

import cv2
import numpy as np


def _handle_cloud(r):
    clouds = []
    for view in ("top", "front", "oblique"):
        red, green, blue = r.rgb(view).astype(np.float32).transpose(2, 0, 1)
        is_green = green > 1.4 * np.maximum(red, blue)
        is_blue = blue > 1.4 * np.maximum(red, green)
        points = r.xyz(view)[(is_green | is_blue) & (np.maximum(green, blue) > 27)]
        clouds.append(points[np.isfinite(points).all(axis=1)])
    return np.concatenate(clouds)


def _grasp(r):
    cloud = _handle_cloud(r)
    if len(cloud) < 100:
        return None
    # Both handles share a horizontal upper surface. Reject mixed-depth
    # pixels on the edges of the fingers by fitting only this height mode.
    z = cloud[:, 2]
    heights, counts = np.unique(np.rint(z * 1000), return_counts=True)
    mode = heights[counts.argmax()] / 1000
    top = cloud[np.abs(z - mode) < .0014]
    if len(top) < 80:
        return None
    rim = np.median(top[:, 2])
    center, sides, angle = cv2.minAreaRect(top[:, :2].astype(np.float32))
    if not (.24 < max(sides) < .44 and .075 < min(sides) < .16):
        return None
    # The long side of the joint rectangle is normal to the outer bars.
    theta = np.deg2rad(angle + (90 if sides[1] > sides[0] else 0))
    axis = np.array([np.cos(theta), np.sin(theta)])
    if axis[1] < 0:
        axis *= -1
    yaw = (np.degrees(np.arctan2(axis[1], axis[0])) + 90) % 180 - 90
    # Side views expose the underside of the square-section bars.
    dz = rim - z
    thickness = np.clip(np.percentile(dz[(dz >= -.002) & (dz < .03)], 99), .017, .022)
    offset = axis * ((max(sides) - thickness) / 2)
    xy = [np.asarray(center) - offset, np.asarray(center) + offset]
    return xy, float(rim - thickness / 2 - .002), float(yaw)


def run(r):
    grasp = _grasp(r)
    if grasp is None:
        # Clear the overhead view if an arm obscures an end of the rectangle.
        pose = [[a["xyz"][0], a["xyz"][1] + s * .13, a["xyz"][2] + .04, 0, -1]
                for s, a in zip((-1, 1), r.arms)]
        r.move([[30, *pose]], "Move wrists apart for a second handle measurement.")
        grasp = _grasp(r)
    if grasp is None:
        return
    xy, z, yaw = grasp

    def row(ticks, rise, grip):
        return [ticks, *[[float(x), float(y), z + rise, yaw, grip] for x, y in xy]]

    r.move([row(35, .088, -1)], "Align open fingers with both outer bars.")
    if max(np.linalg.norm(a["xyz"][:2] - q) for a, q in zip(r.arms, xy)) > .009:
        r.move([row(20, .088, -1)], "Settle lateral tracking before descending.")
    r.move([row(12, .031, -1), row(18, 0, -1), row(18, 0, 1)],
           "Straddle each bar and close at a common depth.")
    if not all(.012 < a["gap"] < .032 for a in r.arms):
        r.move([row(15, 0, -1), row(18, .088, -1)], "Release incomplete grasp and remeasure.")
        grasp = _grasp(r)
        if grasp is None:
            return
        xy, z, yaw = grasp
        r.move([row(20, .088, -1), row(24, -.003, -1), row(18, -.003, 1)],
               "Recenter both hands and grasp slightly deeper.")
        z -= .003
        if not all(.012 < a["gap"] < .032 for a in r.arms):
            return

    # Identical short increments limit differential acceleration under load.
    r.move([row(5, .014, 1), row(5, .028, 1), row(7, .042, 1)],
           "Check the grip during a short synchronized lift.")
    if not all(.012 < a["gap"] < .032 for a in r.arms):
        r.move([row(14, 0, 1), row(14, 0, -1)], "Set down after loss of contact.")
        return
    r.move([row(5, .014 * i, 1) for i in range(4, 10)] + [row(30, .14, 1)],
           "Raise both bars together and hold the pot level.")
