from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from guide import claim_session, draw_guide, instructions
from panel import Panel
from practice import Practice


class BeginnerGuideTests(unittest.TestCase):
    def test_first_five_across_launches(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "guide"
            self.assertEqual([claim_session(path) for _ in range(7)], [1, 2, 3, 4, 5, None, None])

    def test_overlapping_launches_claim_independent_sessions(self):
        with tempfile.TemporaryDirectory() as directory, ThreadPoolExecutor(8) as pool:
            sessions = list(pool.map(claim_session, [Path(directory)] * 8))
            self.assertEqual(sorted(n for n in sessions if n), [1, 2, 3, 4, 5])
            self.assertEqual(sessions.count(None), 3)

    def test_tips_follow_actual_controller_state(self):
        panel = Panel([])
        def tip(tracked=True, active=True, exercise=None, calibrating=False, corner=None):
            return instructions(tracked, active, panel, exercise, calibrating, corner)
        self.assertEqual(tip(False, False)[0], "Show one hand")
        self.assertEqual(tip(active=False)[0], "Activate control")
        self.assertEqual(tip()[0], "Point and click")
        panel.open = True
        self.assertEqual(tip()[0], "Pick a button")
        panel.keyboard = True
        self.assertEqual(tip()[0], "Find an app")
        game = Practice()
        self.assertEqual(tip(exercise=game)[0], "Hit the ring")
        game.hits = len(game.targets)
        self.assertEqual(tip(exercise=game)[0], "Practice complete")
        self.assertIn("bottom right", tip(calibrating=True, corner=(.2, .2))[1])

    def test_sidebar_preserves_camera_pixels(self):
        frame = np.full((240, 320, 3), 123, dtype=np.uint8)
        tips = instructions(True, True, None, None, False, None)
        out = draw_guide(cv2, frame, 1, tips, True)
        self.assertGreater(out.shape[1], frame.shape[1])
        np.testing.assert_array_equal(out[:240, :320], frame)
