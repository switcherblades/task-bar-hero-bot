"""Run: python -m unittest test_bot"""
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image

import config
from states.state_looting import StateLooting
from states.state_synthesis import StateSynthesis
from vision_engine import VisionManager


class VisionTest(unittest.TestCase):
    def test_clicks_best_match_not_first(self):
        target = cv2.imread("images/tab_3.png")
        lookalike = cv2.GaussianBlur(target, (3, 3), 0)
        height, width = target.shape[:2]
        screen = np.zeros((100, 200, 3), np.uint8)
        screen[10:10 + height, 10:10 + width] = lookalike
        screen[50:50 + height, 120:120 + width] = target
        self.assertGreater(cv2.matchTemplate(lookalike, target, cv2.TM_CCOEFF_NORMED).max(), 0.7)
        with patch("pyautogui.screenshot", return_value=Image.fromarray(screen[:, :, ::-1])):
            box = VisionManager()._locate("images/tab_3.png", 0.7)
        self.assertEqual(box, (120, 50, width, height))


@patch("time.sleep")
class StateTest(unittest.TestCase):
    def controller(self, find_and_click):
        self.states = []
        return SimpleNamespace(
            vision=SimpleNamespace(find_and_click=find_and_click, is_image_present=lambda *a, **k: False),
            ui=SimpleNamespace(update_status=lambda text: None),
            change_state=self.states.append,
        )

    def test_synthesis_stops_when_button_missing(self, _):
        clicks = []
        StateSynthesis(self.controller(lambda name, **k: clicks.append(name) or name != "synthesize_blue_btn.png")).synthesize_category("cat_equipment.png")
        self.assertEqual(clicks.count("synthesize_blue_btn.png"), 1)

    def test_synthesis_stops_when_items_never_leave(self, _):
        clicks = []
        StateSynthesis(self.controller(lambda name, **k: clicks.append(name) or True)).synthesize_category("cat_equipment.png")
        self.assertEqual(clicks.count("synthesize_blue_btn.png"), config.MAX_SYNTHESIS_PER_CATEGORY)

    def test_stashes_only_after_interval(self, _):
        state = StateLooting(self.controller(lambda name, **k: False))
        state.enter()
        state.execute()
        self.assertEqual(self.states, [])
        with patch("time.time", return_value=time.time() + config.STASH_INTERVAL + 1), patch("pyautogui.moveRel"), patch("pyautogui.press"):
            state.execute()
        self.assertEqual(self.states, ["STATE_STASHING"])


if __name__ == "__main__":
    unittest.main()
