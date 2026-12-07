import tempfile
import unittest
from pathlib import Path

from gestures import Controller
from practice import Practice, Reach, load_reach, save_reach


class PersonalControls(unittest.TestCase):
    def test_reach_maps_clamps_and_round_trips(self):
        reach = Reach(.25, .3, .75, .7)
        self.assertEqual(reach.project(0, 1), (0, 1))
        self.assertEqual(reach.image_point(*reach.project(.5, .5), 640, 480), (320, 240))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.json"
            self.assertEqual(load_reach(path), Reach())
            save_reach(path, reach)
            self.assertEqual(Controller(load_reach(path)).reach, reach)
            path.write_text("broken")
            self.assertEqual(load_reach(path), Reach())
        with self.assertRaises(ValueError):
            Reach(.6, .7, .4, .8)

    def test_exercise_miss_tracking_loss_and_completion(self):
        game = Practice()
        def step(action, active=True):
            game.update(action, active, Reach(), 640, 480)
        step(("move", 0, 0))
        step(("click",))
        self.assertEqual((game.hits, game.attempts), (0, 1))
        step(None, False)
        step(("click",))
        for target in Practice.targets:
            step(("move", *target))
            step(("click",))
        step(("click",))
        self.assertIsNone(game.target)
        self.assertEqual((game.hits, game.attempts), (5, 6))
