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

    def test_window_pages_refresh_and_selection(self):
        self.panel.list_windows = Mock(return_value=[(f"Window {i}", i) for i in range(6)])
        self.press("windows")
        self.press("win_next")
        self.assertEqual(self.press(("switch", 5)), ("switch", 5))
        self.press("win_prev")
        self.assertEqual(self.press(("switch", 0)), ("switch", 0))
        self.panel.list_windows.return_value = []
        self.press("windows")
        self.assertIn("No windows found", [label for _, label, _ in self.panel.tiles()])
        self.press("menu")
        self.assertEqual(self.panel.section, "menu")

    def test_restore_minimized_and_stale_window(self):
        with patch("desktop.ctypes.windll.user32") as user:
            user.IsWindow.return_value = False
            self.assertIn("closed", execute(("switch", 101), Mock(), "preview"))
            user.SetForegroundWindow.assert_not_called()
            user.IsWindow.return_value = True
            user.IsIconic.return_value = True
            self.assertEqual(execute(("switch", 101), Mock(), "preview"), "Window selected")
            self.assertEqual(user.ShowWindow.call_args.args[1], 9)
            user.SetForegroundWindow.assert_called_once()

    def test_media_keys(self):
        mouse = Mock()
        self.press("media")
        for key in ("volumeup", "volumedown", "volumemute", "playpause"):
            execute(self.press(("media", key)), mouse, "preview")
            mouse.press.assert_called_with(key)
        self.press("menu")
        self.assertEqual(self.panel.section, "menu")
