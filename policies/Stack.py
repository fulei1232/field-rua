"""Stack by fitting the colored top faces to calibrated RGB-D points."""
import cv2
import numpy as np


def _plane(z):
    valid = z[np.isfinite(z)]
    levels, n = np.unique(np.rint(valid * 1000).astype(int), return_counts=True)
    peak = levels[np.argmax(n)] / 1000
    return np.median(valid[abs(valid - peak) <= .0015])


def _locate(r):
    overhead = r.xyz("top")
    table = _plane(overhead[..., 2])
    seen = [[], []]
    for view in ("top", "oblique", "front"):
        cloud = overhead if view == "top" else r.xyz(view)
        red, green, blue = r.rgb(view).astype(float).transpose(2, 0, 1)
        masks = ((red > 1.4 * green) & (red > 1.25 * blue) & (red > 28),
                 (green > 1.18 * red) & (green > 1.18 * blue) & (green > 28))
        height = cloud[..., 2] - table
        for bag, mask in zip(seen, masks):
            # Isolate the largest patch near the work surface, excluding wrist lights.
            mask &= (height > .004) & (height < .115)
            n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"))
            if n > 1:
                main = 1 + np.argmax(stats[1:, -1])
                if stats[main, -1] > 20:
                    bag.append(cloud[labels == main])
    result = []
    for bag in seen:
        if not bag:
            return None
        cloud = np.concatenate(bag)
        z = _plane(cloud[:, 2])
        xy = cloud[abs(cloud[:, 2] - z) < .0014, :2]
        if len(xy) < 15:
            return None
        xy = xy[np.linalg.norm(xy - np.median(xy, axis=0), axis=1) < .048]
        if len(xy) < 15:
            return None
        center, size, yaw = cv2.minAreaRect(xy.astype("float32"))
        if min(size) < .025 or max(size) > .065 or min(size) < .85 * max(size):
            return None
        # In the first image a cube can be above the table. Infer its
        # settled height from its side length, accounting for pixel sampling.
        result.append((np.array(center), np.mean(size) + .0004, yaw, z))
    return table, result[0], result[1]


def run(r):
    home = np.array(r.arms[0]["xyz"])
    def pose(xy, z, yaw, grip):
        return [float(xy[0]), float(xy[1]), float(z), float(yaw), grip]

    park = pose(home[:2], home[2] + .02, 90, -1)
    for trial in range(2):
        # A full approach, transfer and retreat needs at most 317 ticks.
        if r.t > 280:
            return
        scene = _locate(r)
        if scene is None:
            if r.t > 250:
                return
            park = pose(home[:2] + [-.045, -.09], home[2] + .04, 90, -1)
            r.move([[30, park]], "Move the open gripper aside for an unobstructed depth scan.")
            scene = _locate(r)
            if scene is None:
                return
        table, (src, side, a, top), (dst, base, b, _) = scene
        if np.linalg.norm(src - dst) < .01 and top > table + side + .7 * base:
            return
        # Use the nearer wrist orientation unless that finger would hit green.
        yaw = 90 + ((a - 45) % 90 - 45)
        u = np.array([np.cos(np.deg2rad(yaw)), np.sin(np.deg2rad(yaw))])
        if min(np.linalg.norm(dst - src + sign * .047 * u) for sign in (-1, 1)) < .045:
            yaw += 90 if yaw < 90 else -90
        final = yaw + (b - yaw + 45) % 90 - 45
        if final < 5 or final > 175:
            final = yaw
        pick = table + .5 * side + .001
        support = table + base
        clear = support + .5 * side + .046
        r.move([[32, pose(src, clear + .014, yaw, -1)]],
               "Approach the red face with the jaws parallel to its edges.")
        if np.linalg.norm(np.array(r.arms[0]["xyz"]) - [*src, clear + .014]) > .014:
            r.move([[28, park]], "Clear the work area after approach tracking error.")
            continue
        r.move([[12, pose(src, pick + .036, yaw, -1)],
                [14, pose(src, pick, yaw, -1)],
                [16, pose(src, pick, yaw, 1)]],
               "Descend to the red cube midpoint and close.")
        if r.arms[0]["gap"] > .70 * side:
            r.move([[9, pose(src, pick + .032, yaw, 1)],
                    [12, pose(src, clear - .026, yaw, 1)],
                    [12, pose(src, clear, yaw, 1)]],
                   "Lift vertically with the measured grasp width.")
        if not .70 * side < r.arms[0]["gap"] < 1.25 * side:
            r.move([[12, pose(src, r.arms[0]["xyz"][2], yaw, -1)],
                    [17, pose(src, clear, yaw, -1)], [30, park]],
                   "Unexpected finger gap. Reopen, withdraw and measure again.")
            continue
        count = int(np.clip(np.ceil(np.linalg.norm(dst - src) / .03), 4, 12))
        rows = []
        for i in range(1, count + 1):
            t = i / count
            rows.append([8 if i < count else 15,
                         pose(src + t * (dst - src), clear, yaw + t * (final - yaw), 1)])
        r.move(rows, "Carry the held block above green and match the square edges.")
        if r.arms[0]["gap"] < .70 * side:
            r.move([[32, park]], "The gap closed during transfer. Withdraw for a new scan.")
            continue
        landing = support + .5 * side
        r.move([[10, pose(dst, landing + .020, final, 1)],
                [12, pose(dst, landing + .005, final, 1)],
                [16, pose(dst, landing + .0035, final, -1)]],
               "Lower to just above the green face and release.")
        r.move([[20, pose(dst, landing + .11, final, -1)], [34, park], [15, None]],
               "Lift the open jaws vertically and hold clear of the stack.")
        return
