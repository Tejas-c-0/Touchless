import unittest
from unittest.mock import Mock, patch

from desktop import execute
from gestures import Controller, Hand
from panel import Panel


class CameraPanelTests(unittest.TestCase):
    def setUp(self):
        self.panel = Panel([("Calc", "id1"), ("Calendar", "id2"), ("Camera", "id3")])
        self.panel.handle(("panel",), True)

    def press(self, key):
        bounds = next(b for b, _, k in self.panel.tiles() if k == key)
        l, t, r, b = bounds
        self.panel.handle(("move", (l+r)/2, (t+b)/2), True)
        return self.panel.handle(("click",), True)

    def test_search_edit_page_and_launch_exact_result(self):
        self.press("find")
        self.press("C")
        self.press("A")
        self.press("more")
        self.assertEqual(self.press(("app", "id3")), ("app", "id3"))
        self.press("earlier")
        self.press("L")
        self.press("X")
        self.assertIn("No matches", [label for _, label, _ in self.panel.tiles()])
        self.press("del")
        self.assertEqual(self.press(("app", "id2")), ("app", "id2"))

    def test_commands_and_paused_pointer(self):
        for key, command in (("shorts", ("web", "shorts/")), ("youtube", ("web", "")),
                             ("prev", ("short", "up")), ("next", ("short", "down")),
                             ("minimize", ("minimize", ""))):
            self.assertEqual(self.press(key), command)
        self.panel.handle(None, False)
        self.assertIsNone(self.panel.handle(("click",), True))
        self.press("close")
        self.assertFalse(self.panel.open)

    def test_hold_to_open_at_different_camera_rates(self):
        for fps in (8, 15, 30, 60):
            control = Controller()
            actions = []
            now = 0
            for pose in ("palm", "panel", "point", "panel"):
                for _ in range(2 * fps):
                    now += 1/fps
                    action = control.update(Hand(pose, .5, .5, .5, 1), now)
                    if action == ("panel",):
                        actions.append(action)
            self.assertEqual(len(actions), 2, fps)

    def test_windows_routing(self):
        mouse = Mock()
        with patch("desktop.webbrowser.open", return_value=True) as browser:
            execute(("web", "shorts/"), mouse, "preview")
            browser.assert_called_once_with("https://www.youtube.com/shorts/", new=2)
        with patch("desktop.subprocess.Popen") as launch:
            execute(("app", "Vendor.App!Main"), mouse, "preview")
            launch.assert_called_once_with(["explorer.exe", "shell:AppsFolder\\Vendor.App!Main"])
        with patch("desktop.foreground", return_value=(123, "preview")):
            self.assertIn("Focus", execute(("minimize", ""), mouse, "preview"))
        with patch("desktop.foreground", return_value=(123, "Notes")):
            execute(("short", "down"), mouse, "preview")
            mouse.press.assert_not_called()
        with patch("desktop.foreground", return_value=(123, "A Short - YouTube - Edge")):
            execute(("short", "down"), mouse, "preview")
            mouse.press.assert_called_once_with("down")
