import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from gestures import Controller, Hand, interpret
from main import dispatch, watch_escape


class Controls(unittest.TestCase):
    def setUp(self):
        self.control = Controller()
        self.time = 0

    def frame(self, pose, dt=0.1, x=0.5, y=0.5, pinch=1):
        self.time += dt
        return self.control.update(Hand(pose, x, y, y, pinch), self.time)

    def hold(self, pose):
        return [self.frame(pose) for _ in range(15)]

    def activate(self):
        self.hold("palm")
        self.assertTrue(self.control.active)

    def test_toggle_and_tracking_loss(self):
        self.assertIsNone(self.frame("point"))
        self.activate()
        self.hold("palm")
        self.assertTrue(self.control.active)
        self.frame("rest")
        self.hold("palm")
        self.assertFalse(self.control.active)
        self.frame("rest")
        self.activate()
        self.control.update(None, self.time)
        self.assertIsNone(self.frame("point"))

    def test_stale_frames_pause(self):
        self.activate()
        self.assertIsNone(self.frame("point", dt=1))
        self.assertFalse(self.control.active)

    def test_smoothing(self):
        self.activate()
        self.assertEqual(self.frame("point", x=0), ("move", 0, 0.5))
        _, x, _ = self.frame("point", x=1)
        self.assertTrue(0 < x < 1)

    def test_click_release_and_cooldown(self):
        self.activate()
        self.assertNotIn(("click",), self.hold("pinch"))
        self.frame("point")
        self.frame("pinch")
        self.assertEqual(self.frame("pinch"), ("click",))
        self.frame("point", dt=0.02)
        self.frame("pinch")
        self.assertIsNone(self.frame("pinch"))
        self.assertNotIn(("click",), self.hold("pinch"))
        self.frame("point")
        self.assertEqual(self.hold("pinch").count(("click",)), 1)

    def test_back_requires_hold_and_release(self):
        self.activate()
        self.assertIsNone(self.frame("back"))
        self.frame("rest")
        self.assertEqual(self.hold("back").count(("back",)), 1)
        self.assertNotIn(("back",), self.hold("back"))

    def test_scroll_direction_and_rate(self):
        self.activate()
        self.frame("scroll")
        self.assertEqual(self.frame("scroll", dt=0.2, y=0.4), ("scroll", 3))
        self.assertIsNone(self.frame("scroll", dt=0.04, y=0.5))
        self.assertEqual(self.frame("scroll", dt=0.15, y=0.5), ("scroll", -3))

    def test_landmark_geometry(self):
        points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]
        points[5].x, points[17].x, points[4].x = 0.4, 0.6, 0.3
        for tip, expected in zip((8, 12, 16, 20), ("point", "back", "scroll", "palm")):
            points[tip].y = 0.3
            self.assertEqual(interpret(points, 640, 480).pose, expected)
        points[8].y = points[12].y = points[16].y = points[20].y = 0.5
        points[4].x = 0.5
        self.assertEqual(interpret(points, 640, 480).pose, "pinch")

    def test_windows_actions(self):
        mouse = Mock()
        for action in [("move", 1, 0), ("click",), ("scroll", -3), ("back",)]:
            dispatch(mouse, action, (1920, 1080))
        mouse.moveTo.assert_called_once_with(1918, 1)
        mouse.click.assert_called_once_with()
        mouse.scroll.assert_called_once_with(-3)
        mouse.hotkey.assert_called_once_with("alt", "left")

    def test_escape_signal(self):
        stop = threading.Event()
        with patch("main.ctypes.windll.user32.GetAsyncKeyState", return_value=0x8000) as key:
            watch_escape(stop)
        key.assert_called_once_with(27)
        self.assertTrue(stop.is_set())


if __name__ == "__main__":
    unittest.main()
