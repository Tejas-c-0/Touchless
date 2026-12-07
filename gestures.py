"""Single-hand gesture recognition. Coordinates are from the mirrored camera."""
from dataclasses import dataclass
from math import dist, exp
from practice import Reach


@dataclass(frozen=True)
class Hand:
    pose: str
    x: float
    y: float
    palm_y: float
    pinch: float


def interpret(points, width, height):
    """Use pixel distances for shape, normalized coordinates for movement."""
    p = [(v.x * width, v.y * height) for v in points]
    span = dist(p[5], p[17])
    if span < 10:
        return None
    fingers = tuple(p[t][1] < p[t - 2][1] - 0.12 * span for t in (8, 12, 16, 20))
    poses = {(True, True, True, True): "palm", (True, True, True, False): "scroll",
             (True, True, False, False): "back", (True, False, False, False): "point",
             (True, False, False, True): "panel"}
    pose = poses.get(fingers, "rest")
    pinch = dist(p[4], p[8]) / span
    # The index may curl during a pinch. A preceding point must arm the click.
    if not any(fingers[1:]) and pinch < 0.34:
        pose = "pinch"
    return Hand(pose, points[8].x, points[8].y, points[9].y, pinch)


class Controller:
    def __init__(self, reach=Reach()):
        self.reach = reach
        self.active = False
        self.previous = None
        self.pose = None
        self.since = 0.0
        self.fired = False
        self.cursor = None
        self.click_armed = False
        self.last_click = self.last_scroll = float("-inf")
        self.anchor = 0.0

    def update(self, hand, now):
        dt = now - self.previous if self.previous is not None else 0
        self.previous = now
        if hand is None or dt > 0.5:
            self.active = False
            self.pose = self.cursor = None
            self.click_armed = False
            return None
        if hand.pose != self.pose:
            self.pose, self.since, self.fired = hand.pose, now, False
            self.anchor = hand.palm_y
        held = now - self.since
        if self.pose != "point":
            self.cursor = None
        if self.pose not in ("point", "pinch"):
            self.click_armed = False
        if self.pose == "palm" and held >= 0.9 and not self.fired:
            self.active = not self.active
            self.fired = True
        if not self.active:
            return None
        if self.pose == "panel" and held >= 0.8 and not self.fired:
            self.fired = True
            return ("panel",)
        if self.pose == "point":
            if hand.pinch >= 0.50:
                self.click_armed = True
            target = self.reach.project(hand.x, hand.y)
            if self.cursor is None:
                self.cursor = target
            else:
                alpha = 1 - exp(-dt / 0.09)
                self.cursor = tuple(a + alpha * (b - a) for a, b in zip(self.cursor, target))
            return ("move", *self.cursor)
        if self.pose == "pinch" and self.click_armed and held >= 0.06:
            self.click_armed = False
            if now - self.last_click >= 0.35:
                self.last_click = now
                return ("click",)
        if self.pose == "back" and held >= 0.8 and not self.fired:
            self.fired = True
            return ("back",)
        if self.pose == "scroll" and held >= 0.12:
            delta = self.anchor - hand.palm_y
            if abs(delta) >= 0.055 and now - self.last_scroll >= 0.16:
                self.anchor, self.last_scroll = hand.palm_y, now
                return ("scroll", 3 if delta > 0 else -3)
        return None
