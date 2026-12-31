"""Run: python -m unittest test_bot"""
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
import pyautogui
from PIL import Image

import config
from states.state_looting import StateLooting
from states.state_stashing import StateStashing
from states.state_synthesis import StateSynthesis
from vision_engine import BotInterrupted, VisionManager


@contextmanager
def fake_screen(screen, game):
    image = Image.fromarray(screen[:, :, ::-1])

    def screenshot(region=None):
        if region is None:
            return image
        left, top, width, height = region
        return image.crop((left, top, left + width, top + height))

    with patch("pyautogui.screenshot", screenshot), patch("vision_engine.game_region", return_value=game):
        yield


class VisionTest(unittest.TestCase):
    def test_clicks_best_match_not_first(self):
        target = cv2.imread("images/tab_3.png")
        lookalike = cv2.GaussianBlur(target, (3, 3), 0)
        height, width = target.shape[:2]
        screen = np.zeros((100, 200, 3), np.uint8)
        screen[10:10 + height, 10:10 + width] = lookalike
        screen[50:50 + height, 120:120 + width] = target
        self.assertGreater(cv2.matchTemplate(lookalike, target, cv2.TM_CCOEFF_NORMED).max(), 0.7)
        with fake_screen(screen, (0, 0, 200, 100)):
            box = VisionManager()._locate("images/tab_3.png", 0.7)
        self.assertEqual(box, (120, 50, width, height))

    def test_ignores_matches_outside_game_window(self):
        target = cv2.imread("images/tab_3.png")
        height, width = target.shape[:2]
        screen = np.zeros((100, 200, 3), np.uint8)
        screen[10:10 + height, 10:10 + width] = target
        with fake_screen(screen, (100, 0, 100, 100)):
            self.assertIsNone(VisionManager()._locate("images/tab_3.png", 0.7))
        with fake_screen(screen, (5, 5, 100, 90)):
            self.assertEqual(VisionManager()._locate("images/tab_3.png", 0.7), (10, 10, width, height))
        with fake_screen(screen, None):
            self.assertIsNone(VisionManager()._locate("images/tab_3.png", 0.7))

    def test_pause_stops_before_the_next_click(self):
        vision = VisionManager()
        answers = iter([False, True])  # paused while the image was being searched for
        vision.interrupted = lambda: next(answers)
        with patch.object(vision, "_draw_debug_box"), fake_screen(cv2.imread("images/tab_3.png"), (0, 0, 21, 17)), patch("pyautogui.click") as click:
            self.assertRaises(BotInterrupted, vision.find_and_click, "tab_3.png")
        click.assert_not_called()

    def test_failsafe_is_not_swallowed(self):
        vision = VisionManager()
        with patch.object(vision, "_draw_debug_box"), fake_screen(cv2.imread("images/tab_3.png"), (0, 0, 21, 17)), patch("pyautogui.click", side_effect=pyautogui.FailSafeException):
            self.assertRaises(pyautogui.FailSafeException, vision.find_and_click, "tab_3.png")

    def test_inventory_full_reads_last_slot(self):
        hero = cv2.imread("images/test_hero_full.png")
        region = (0, 0, hero.shape[1], hero.shape[0])
        with fake_screen(hero, region):
            self.assertTrue(VisionManager().is_inventory_full())
        hero[327:356, 265:294] = cv2.imread("images/hero_row3_last_slot_empty.png")
        with fake_screen(hero, region):
            self.assertFalse(VisionManager().is_inventory_full())
        with fake_screen(np.zeros_like(hero), region):
            self.assertFalse(VisionManager().is_inventory_full())


@patch("time.sleep")
class StateTest(unittest.TestCase):
    def controller(self, find_and_click, full=False):
        self.states = []
        return SimpleNamespace(
            vision=SimpleNamespace(find_and_click=find_and_click, is_image_present=lambda *a, **k: False, is_inventory_full=lambda: full),
            ui=SimpleNamespace(update_status=lambda text: None),
            change_state=self.states.append,
            maintenance_mode=False,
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

    def test_full_inventory_is_stashed_before_the_interval(self, _):
        state = StateLooting(self.controller(lambda name, **k: False, full=True))
        state.enter()
        state.execute()
        self.assertEqual(self.states, [])
        with patch("time.time", return_value=time.time() + config.FULL_INVENTORY_INTERVAL + 1):
            state.execute()
        self.assertEqual(self.states, ["STATE_STASHING"])

    def test_synthesizes_when_stash_did_not_take_everything(self, _):
        for full, expected in ((True, "STATE_SYNTHESIS"), (False, "STATE_LOOTING")):
            StateStashing(self.controller(lambda name, **k: True, full)).execute()
            self.assertEqual(self.states, [expected])


if __name__ == "__main__":
    unittest.main()
