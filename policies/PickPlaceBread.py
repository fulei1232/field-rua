"""Pick the loaf and release it over the matching marker in the grid."""
import cv2
import numpy as np


def _scan(r, view="top", floor=None):
    cloud = r.xyz(view)
    rgb = r.rgb(view).astype(float)
    z = cloud[:, :, 2]
    # The large horizontal bin floors lie within reach below the open hand.
    if floor is None:
        hand_z = r.arms[0]["xyz"][2]
        band = z[(z > hand_z - .44) & (z < hand_z - .07)]
        levels, counts = np.unique(np.round(band, 3), return_counts=True)
        floor = float(levels[counts.argmax()])
    # Both the bread and its gray visual marker have two rounded ridges.
    cap = (z > floor + .037) & (z < floor + .054)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cap.astype("uint8"))
    best = {}
    for i in range(1, n):
        x, y, w, h, size = stats[i]
        if size < 35:
            continue
        box = np.s_[y:y+h, x:x+w]
        mask = labels[box] == i
        pts = cloud[box][mask]
        center, (a, b), angle = cv2.minAreaRect(pts[:, :2].astype("float32"))
        short, long = sorted((a, b))
        if not (.020 < short < .049 and .032 < long < .061):
            continue
        if abs(np.percentile(pts[:, 2], 95) - floor - .050) > .003:
            continue
        red, green, blue = np.median(rgb[box][mask], axis=0)
        if red - blue > 50 and red > green + 18:
            kind = "loaf"
        elif red - blue < 35 and red > 55:
            kind = "marker"
        else:
            continue
        error = abs(short - .040) + abs(long - .047)
        if kind not in best or error < best[kind][0]:
            # Choose the face normal requiring less wrist rotation from +y.
            yaw = (angle - 45) % 90 + 45
            best[kind] = (error, np.array(center), yaw)
    return floor, best


def _locate(r, seen=None):
    floor, top = _scan(r)
    best = dict(seen or {})
    for view in ("top", "oblique"):
        observations = top if view == "top" else _scan(r, view, floor)[1]
        for key, value in observations.items():
            if key not in best or value[0] < best[key][0]:
                best[key] = value
        if len(best) == 2 and max(item[0] for item in best.values()) < .005:
            break
    return floor, best


def _pose(xy, z, yaw=90., grip=-1):
    return [float(xy[0]), float(xy[1]), float(z), float(yaw), grip]


def run(r):
    start = np.array(r.arms[0]["xyz"][:2])
    floor, seen = _locate(r)
    park = start + [-.085, .17]
    if len(seen) < 2 or seen["loaf"][0] > .006:
        r.move([[35, _pose(park, floor + .20)]],
               "Incomplete view of the loaf or marker. Move the open arm clear.")
        floor, seen = _locate(r, seen)
    if "marker" not in seen:
        return
    goal = seen["marker"][1]
    high = floor + .168
    for attempt in range(2):
        if "loaf" not in seen:
            return
        _, source, yaw = seen["loaf"]
        if attempt:
            # Try the other pair of faces after an empty or slipping grasp.
            yaw = (yaw + 90) % 180
        r.move([[35, _pose(source, floor + .12, yaw)]],
               "Hover over the colored loaf with fingers parallel to its sides.")
        measured = np.array(r.arms[0]["xyz"][:2])
        pick = source + np.clip(source - measured, -.003, .003)
        r.move([[14, _pose(pick, floor + .059, yaw)],
                [17, _pose(pick, floor + .022, yaw)],
                [17, _pose(pick, floor + .022, yaw, 1)]],
               "Correct the horizontal offset, descend to mid-height and close.")
        if .026 < r.arms[0]["gap"] < .060:
            r.move([[11, _pose(pick, floor + .064, yaw, 1)],
                    [11, _pose(pick, floor + .110, yaw, 1)],
                    [15, _pose(pick, high, yaw, 1)]],
                   "Finger separation is consistent with the loaf. Lift vertically.")
            if .026 < r.arms[0]["gap"] < .060:
                break
        r.move([[14, _pose(r.arms[0]["xyz"][:2], r.arms[0]["xyz"][2], yaw)],
                [23, _pose(pick, high, yaw)],
                [35, _pose(park, floor + .20)]],
               "Grip is outside the expected width. Open, retract and clear the view.")
        if attempt == 0:
            _, seen = _locate(r)
    else:
        return

    # Interpolate to limit lateral acceleration, then settle over the marker.
    p = np.array(r.arms[0]["xyz"][:2])
    count = int(np.clip(np.ceil(np.linalg.norm(goal - p) / .057), 2, 13))
    route = [[8, _pose(pt, high, yaw, 1)] for pt in np.linspace(p, goal, count + 1)[1:]]
    route[-1][0] = 19
    r.move(route, "Carry the loaf over the divider to the matching gray marker.")
    if r.arms[0]["gap"] < .026:
        r.move([[35, _pose(start, high)], [12, _pose(start, high)]],
               "Grip was lost during transit. Withdraw with fingers open.")
        return
    release = floor + .046
    r.move([[15, _pose(goal, floor + .100, yaw, 1)],
            [20, _pose(goal, release, yaw, 1)],
            [16, _pose(goal, release, yaw)],
            [23, _pose(goal, high, yaw)],
            [34, _pose(start, floor + .188)],
            [12, _pose(start, floor + .188)]],
           "Lower into the target cell, release, withdraw and hold clear.")
