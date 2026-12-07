"""Personal reach calibration and an offline pointer accuracy exercise."""
import json
import os
from dataclasses import asdict, dataclass
from math import hypot
from pathlib import Path
from tempfile import NamedTemporaryFile


@dataclass(frozen=True)
class Reach:
    left: float = 0.15
    top: float = 0.15
    right: float = 0.85
    bottom: float = 0.85

    def __post_init__(self):
        for lo, hi in ((self.left, self.right), (self.top, self.bottom)):
            if not (0 <= lo < hi <= 1 and hi - lo >= 0.12):
                raise ValueError("Use ordered corners at least 12% of the frame apart on both axes.")

    def project(self, x, y):
        return tuple(max(0.0, min(1.0, (v - lo) / (hi - lo)))
                     for v, lo, hi in ((x, self.left, self.right), (y, self.top, self.bottom)))

    def image_point(self, x, y, w, h):
        return (round((self.left + x * (self.right - self.left)) * w),
                round((self.top + y * (self.bottom - self.top)) * h))


def load_reach(path):
    try:
        return Reach(**json.loads(path.read_text(encoding="utf8")))
    except FileNotFoundError:
        return Reach()
    except (ValueError, TypeError):
        print("Invalid reach profile. Using the default reach area.")
        return Reach()


def save_reach(path, reach):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(asdict(reach)), encoding="utf8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Practice:
    targets = ((0.5, 0.5), (0.2, 0.3), (0.8, 0.7), (0.8, 0.3), (0.2, 0.7))

    def __init__(self):
        self.hits = self.attempts = 0
        self.pointer = None

    @property
    def target(self):
        return self.targets[self.hits] if self.hits < len(self.targets) else None

    def update(self, action, active, reach, w, h):
        if not active:
            self.pointer = None
        elif self.target and action:
            if action[0] == "move":
                self.pointer = action[1:]
            elif action[0] == "click" and self.pointer:
                self.attempts += 1
                x, y = reach.image_point(*self.pointer, w, h)
                tx, ty = reach.image_point(*self.target, w, h)
                if hypot(x - tx, y - ty) <= target_radius(reach, w, h):
                    self.hits += 1


def target_radius(reach, w, h):
    return max(4, round(min((reach.right - reach.left) * w,
                            (reach.bottom - reach.top) * h) * 0.07))
