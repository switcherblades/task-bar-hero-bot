"""Run: python -m unittest test_bot"""
import sys
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import cv2
import numpy as np
import pyautogui
from PIL import Image

import config
from states.state_looting import StateLooting, vary
from states.panels import keep_panels_open, open_portal
from states.state_plague import StatePlague
from states.state_rift import StateRift
from states.state_stashing import StateStashing
from states.state_synthesis import StateSynthesis
import vision_engine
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

    @unittest.skipUnless(sys.platform.startswith("linux"), "X11 only")
    def test_window_lookup_reuses_one_connection(self):
        vision_engine._x_display.cache_clear()
        self.addCleanup(vision_engine._x_display.cache_clear)
        with patch("Xlib.display.Display", MagicMock()) as display:
            vision_engine.game_region()
            vision_engine.game_region()
        display.assert_called_once()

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

    def test_counts_inventory_items(self):
        hero = cv2.imread("images/test_hero_full.png")
        region = (0, 0, hero.shape[1], hero.shape[0])
        with fake_screen(hero, region):
            self.assertEqual(VisionManager().inventory_count(), 21)
        empty = cv2.imread("images/hero_row3_last_slot_empty.png")
        hero[327:356, 265:294] = hero[247:276, 25:54] = empty
        with fake_screen(hero, region):
            self.assertEqual(VisionManager().inventory_count(), 19)
        with fake_screen(np.zeros_like(hero), region):
            self.assertIsNone(VisionManager().inventory_count())

    def test_counts_cube_items(self):
        title = cv2.imread("images/cube_title.png")
        screen = np.full((300, 200, 3), 18, np.uint8)
        screen[10:32, 40:110] = title
        for filled in range(10):
            with fake_screen(screen, (0, 0, 200, 300)):
                self.assertEqual(VisionManager().cube_count(), filled)
            if filled < 9:
                y, x = 136 + 40 * (filled // 3), 21 + 40 * (filled % 3)
                screen[y + 5:y + 20, x + 5:x + 20] = 230

    def test_finds_plague_chests(self):
        cards = cv2.imread("images/test_plague_chests.png")
        with fake_screen(cards, (0, 0, cards.shape[1], cards.shape[0])):
            blue, brown = (VisionManager()._locate(f"images/{name}", config.CHESTS[name])
                           for name in ("blue_chest_plague.png", "brown_chest_plague.png"))
        self.assertTrue(blue and blue[0] < 60, blue)
        self.assertTrue(brown and brown[0] > 80, brown)

    def test_reads_item_colours_in_the_cube(self):
        cube = cv2.imread("images/test_cube_corrosion.png")
        with fake_screen(cube, (0, 0, cube.shape[1], cube.shape[0])):
            self.assertEqual(VisionManager().cube_grades(), ["gray"] * 4 + ["green"] * 5)

    def test_reads_contamination(self):
        portal = cv2.imread("images/test_portal_plague.png")
        region = (0, 0, portal.shape[1], portal.shape[0])
        with fake_screen(portal, region):
            self.assertAlmostEqual(VisionManager().contamination(), 364, delta=2)
            self.assertFalse(VisionManager().is_image_present("plague_node.png", 0.97))
        with fake_screen(np.zeros_like(portal), region):
            self.assertIsNone(VisionManager().contamination())

    def test_sees_the_rift_lightning_only_when_it_is_there(self):
        game = cv2.imread("images/test_rift.png")
        region = (0, 0, game.shape[1], game.shape[0])
        with fake_screen(game, region):
            self.assertTrue(VisionManager().rift_ready())
        for colour in ((0, 0, 0), (255, 255, 255), (40, 30, 200)):  # nothing, a stage change, the boss orb
            other = game.copy()
            other[530:590, 0:60] = colour
            with fake_screen(other, region):
                self.assertFalse(VisionManager().rift_ready())

    def test_yellow_damage_number_is_not_a_rift(self):
        game = cv2.imread("images/test_rift.png")
        later = game.copy()
        later[530:590, 0:60] = 0
        region = (0, 0, game.shape[1], game.shape[0])
        with patch("time.sleep"), fake_screen(game, region):
            real, shots = pyautogui.screenshot, iter([1, 1, 1])

            def passing(*args, **kwargs):  # yellow on the first frames only
                if next(shots, None):
                    return real(*args, **kwargs)
                with fake_screen(later, region):
                    return pyautogui.screenshot(*args, **kwargs)
            with patch("pyautogui.screenshot", passing):
                self.assertFalse(VisionManager().rift_ready())

    def test_closes_only_known_popups(self):
        error = cv2.imread("images/errorConfirm.png")
        other = error.copy()
        other[80:145, 15:250] = 25  # same window, different message
        for screen, clicks in ((error, 1), (other, 0)):
            vision = VisionManager()
            with patch.object(vision, "_draw_debug_box"), fake_screen(screen, (0, 0, 265, 230)), patch("pyautogui.click") as click:
                self.assertEqual(vision.close_popups(), bool(clicks))
            self.assertEqual(click.call_count, clicks)
            if clicks:
                x, y = click.call_args.args
                self.assertTrue(90 < x < 168 and 182 < y < 208, (x, y))  # inside the Confirm button


@patch("time.sleep")
class StateTest(unittest.TestCase):
    def controller(self, find_and_click, items=0, cube=9):
        self.states, self.plague, self.rift, self.target = [], False, False, 200
        return SimpleNamespace(
            vision=SimpleNamespace(find_and_click=find_and_click, is_image_present=lambda *a, **k: False, close_popups=lambda: False, move_away=lambda: None, rift_ready=lambda: self.rift,
                                   inventory_count=lambda: items() if callable(items) else items, cube_count=lambda: cube() if callable(cube) else cube),
            ui=SimpleNamespace(update_status=lambda text: None, plague_enabled=lambda: self.plague, plague_target=lambda: self.target),
            change_state=self.states.append,
            maintenance_mode=False,
            rift_return_at=None,
            plague_retry_at=None,
        )

    def test_synthesis_stops_when_button_missing(self, _):
        clicks = []
        StateSynthesis(self.controller(lambda name, **k: clicks.append(name) or name != "synthesize_blue_btn.png")).synthesize_category("cat_equipment.png")
        self.assertEqual(clicks.count("synthesize_blue_btn.png"), 1)

    def test_synthesis_stops_when_items_never_leave(self, _):
        clicks = []
        StateSynthesis(self.controller(lambda name, **k: clicks.append(name) or True)).synthesize_category("cat_equipment.png")
        self.assertEqual(clicks.count("synthesize_blue_btn.png"), config.MAX_SYNTHESIS_PER_CATEGORY)

    def test_intervals_vary_but_never_exceed_the_setting(self, _):
        values = [vary(100) for _ in range(1000)]
        self.assertGreater(len(set(values)), 900)
        self.assertTrue(all(70 <= value <= 100 for value in values))

    def test_stashes_only_after_interval(self, _):
        state = StateLooting(self.controller(lambda name, **k: False))
        state.enter()
        state.execute()
        self.assertEqual(self.states, [])
        with patch("time.time", return_value=time.time() + config.STASH_INTERVAL + 1), patch("pyautogui.moveRel"), patch("pyautogui.press"):
            state.execute()
        self.assertEqual(self.states, ["STATE_STASHING"])

    def test_stashes_early_only_with_enough_items(self, _):
        for items, expected in ((config.STASH_AT_ITEMS, ["STATE_STASHING"]), (config.STASH_AT_ITEMS - 1, []), (None, [])):
            state = StateLooting(self.controller(lambda name, **k: False, items))
            state.enter()
            with patch("time.time", return_value=time.time() + config.MIN_STASH_INTERVAL + 1):
                state.execute()
            self.assertEqual(self.states, expected)

    def test_stops_at_the_tab_that_took_everything(self, _):
        clicks, counts = [], iter([5, 2, 0, 0])
        StateStashing(self.controller(lambda name, **k: clicks.append(name) or True, lambda: next(counts))).execute()
        self.assertEqual([c for c in clicks if c.startswith("tab_")], ["tab_1.png", "tab_2.png"])
        self.assertEqual(self.states, ["STATE_LOOTING"])

    def test_synthesizes_when_stash_did_not_take_everything(self, _):
        StateStashing(self.controller(lambda name, **k: True, 21)).execute()
        self.assertEqual(self.states, ["STATE_SYNTHESIS"])

    def test_synthesis_moves_the_mouse_off_the_tooltip_before_auto_fill(self, _):
        actions = []
        controller = self.controller(lambda name, **k: actions.append(name) or True, cube=8)
        controller.vision.move_away = lambda: actions.append("move_away")
        StateSynthesis(controller).synthesize_category("cat_equipment.png")
        self.assertEqual(actions[:4], ["dropdown_btn.png", "cat_equipment.png", "move_away", "auto_fill_btn.png"])

    def test_synthesis_needs_nine_items(self, _):
        clicks = []
        StateSynthesis(self.controller(lambda name, **k: clicks.append(name) or True, cube=8)).synthesize_category("cat_equipment.png")
        self.assertNotIn("synthesize_blue_btn.png", clicks)

    def test_opens_a_closed_cube_or_skips(self, _):
        # opens at once, opens after a lost click, never opens
        for closed_reads, opens in ((1, True), (2, True), (9, False)):
            clicks, counts = [], iter([None] * closed_reads)
            controller = self.controller(lambda name, **k: clicks.append(name) or True, cube=lambda: next(counts, 0))
            controller.vision.is_image_present = lambda *a, **k: True
            StateSynthesis(controller).execute()
            self.assertEqual(clicks[0], "cube_icon.png")
            self.assertEqual("auto_fill_btn.png" in clicks, opens)
            self.assertEqual(self.states, ["STATE_LOOTING"])

    def run_plague(self, contamination, inside, grades=(), after=None, portal=True, materials=True, cube=0, target=200):
        """Runs one check and returns the images clicked. `grades` are the successive fills of the cube."""
        clicks, readings, fills = [], iter([contamination, after if after is not None else contamination]), iter(grades)
        controller = self.controller(lambda name, **k: clicks.append(name) or True, cube=cube)
        self.target = target
        controller.vision.is_image_present = lambda name, **k: {
            "plague_node.png": not inside, "autofill_materials.png": materials}.get(name, portal)
        controller.vision.contamination = lambda: next(readings)
        controller.vision.cube_grades = lambda: next(fills, [])
        controller.vision.scroll_up = lambda *a: None
        controller.vision.move_away = lambda: clicks.append("away")
        StatePlague(controller).execute()
        self.assertEqual(self.states, ["STATE_LOOTING"])
        return clicks

    def test_plague_stage_choice(self, _):
        self.assertNotIn("stage_3_9.png", self.run_plague(300, inside=True))
        self.assertNotIn("stage_3_9.png", self.run_plague(100, inside=True))
        self.assertEqual(self.run_plague(40, inside=True)[-2:], ["stage_3_9.png", "away"])
        self.assertIn("plague_node.png", self.run_plague(200, inside=False))
        self.assertNotIn("plague_node.png", self.run_plague(100, inside=False))
        self.assertIn("plague_node.png", self.run_plague(100, inside=False, grades=[["blue"] * 9], after=210))
        self.assertNotIn("stage_3_9.png", self.run_plague(None, inside=False))
        self.assertNotIn("stage_3_9.png", self.run_plague(10, inside=False, portal=False))

    def test_opens_the_portal_after_a_lost_click(self, _):
        clicks = []
        vision = SimpleNamespace(find_and_click=lambda name, **k: clicks.append(name), is_image_present=lambda *a, **k: len(clicks) > 1)
        self.assertTrue(open_portal(vision))
        self.assertEqual(clicks, ["portal_icon.png"] * 2)

    def test_reopens_only_what_is_closed(self, _):
        for stash, cube, recipe, expected in (
            (True, True, "synthesis_header.png", []),
            (False, True, "synthesis_header.png", ["hero_title.png"]),
            (True, False, "synthesis_header.png", ["cube_icon.png"]),
            (True, True, "corrosion_header.png", ["cube_title.png"] * 2),
        ):
            panels, clicks = {"stash": stash, "cube": cube, "recipe": recipe}, []

            def click(name, **k):
                clicks.append(name)
                panels.update({"hero_title.png": {"stash": True}, "cube_icon.png": {"cube": True},
                               "cube_title.png": {"recipe": "synthesis_header.png"}}[name])
            keep_panels_open(SimpleNamespace(
                find_and_click=click, move_away=lambda: None, cube_count=lambda: 0 if panels["cube"] else None,
                is_image_present=lambda name, **k: panels["stash"] if name == "stash_title.png" else panels["cube"] and panels["recipe"] == name))
            self.assertEqual(clicks, expected)

    def test_refused_entry_is_not_reported_as_entered(self, _):
        with self.assertLogs(level="INFO") as logs:
            self.run_plague(300, inside=False)
        self.assertIn("did not let us", logs.output[-1])

    def test_corrosion_burns_only_allowed_grades(self, _):
        good = ["green"] * 5 + ["blue"] * 4
        self.assertEqual(self.run_plague(100, True, [good, good]).count("corrode_btn.png"), 2)
        self.assertEqual(self.run_plague(300, True, [good]).count("corrode_btn.png"), 0)
        self.assertEqual(self.run_plague(100, True, [good] * 99, target=500).count("corrode_btn.png"), config.MAX_CORROSIONS)
        self.assertEqual(self.run_plague(100, True, [good] * 9, cube=9).count("corrode_btn.png"), 1)  # never finishes
        self.assertIn("cat_materials.png", self.run_plague(100, True, [good]))
        self.assertNotIn("corrode_btn.png", self.run_plague(100, True, [good], materials=False))
        for bad in ("orange", "unknown", "white"):
            clicks = self.run_plague(100, True, [good[:-1] + [bad]])
            self.assertNotIn("corrode_btn.png", clicks)
            self.assertIn("back_arrow_btn.png", clicks)

    def test_waits_before_clicking_and_logs_every_chest(self, sleep):
        delays = []

        def click(name, **k):
            delays.append(sleep.call_args_list[-1].args[0])
            return name in ("blue_chest.png", "gold_chest.png")
        state = StateLooting(self.controller(click))
        state.controller.vision.is_image_present = lambda name, **k: name in ("blue_chest.png", "stash_title.png", "synthesis_header.png")
        with self.assertLogs(level="INFO") as logs:
            state.enter()
            state.execute()
        self.assertEqual(len(delays), len(config.CHESTS))
        self.assertTrue(config.CHEST_DELAY[0] <= delays[0] <= config.CHEST_DELAY[1], delays)
        self.assertEqual([line for line in logs.output if "Clicked" in line],
                         ["INFO:root:Clicked blue_chest.png.", "INFO:root:Clicked gold_chest.png."])

    def test_slider_sets_when_to_enter_and_how_much_to_burn(self, _):
        good = [["blue"] * 9] * 99
        self.assertIn("plague_node.png", self.run_plague(120, inside=False, target=120))
        self.assertNotIn("plague_node.png", self.run_plague(300, inside=False, target=400))
        for contamination, target, burns in ((120, 100, 0), (120, 130, 1), (120, 200, 3)):
            self.assertEqual(self.run_plague(contamination, False, good, target=target).count("corrode_btn.png"), burns)

    def test_moving_the_slider_checks_at_once(self, _):
        state = StateLooting(self.controller(lambda name, **k: False))
        self.plague = True
        state.enter()
        state.execute()
        state.execute()
        self.assertEqual(self.states, ["STATE_PLAGUE"])
        self.target = 120
        state.execute()
        state.execute()
        self.assertEqual(self.states, ["STATE_PLAGUE"] * 2)

    def test_unreadable_portal_is_checked_again_in_a_minute(self, _):
        controller = self.controller(lambda name, **k: False)
        self.plague = True
        looting, plague = StateLooting(controller), StatePlague(controller)
        looting.enter()
        now = time.time()
        with patch("time.time", side_effect=lambda: now), patch("pyautogui.moveRel"), patch("pyautogui.press"):
            def checks_after(seconds):
                nonlocal now
                now += seconds
                self.states.clear()
                looting.execute()
                return "STATE_PLAGUE" in self.states
            self.assertTrue(checks_after(0))
            for _ in range(StatePlague.MAX_RETRIES):
                plague.execute()
                self.assertFalse(checks_after(30))
                self.assertTrue(checks_after(31))
            plague.execute()  # gives up until the next regular check
            self.assertFalse(checks_after(61))
            self.assertTrue(checks_after(config.PLAGUE_INTERVAL))
            plague.read_portal = lambda: (300, True)
            plague.execute()
            self.assertFalse(checks_after(61))

    def test_plague_check_follows_the_checkbox(self, _):
        state = StateLooting(self.controller(lambda name, **k: False))
        state.enter()
        state.execute()
        self.assertEqual(self.states, [])
        self.plague = True
        state.execute()
        state.execute()
        self.assertEqual(self.states, ["STATE_PLAGUE"])

    def rift_state(self, contamination, inside, let_in=True):
        """A StateRift whose portal shows the given values and whether the game lets the heroes in."""
        self.clicks = []
        state = StateRift(self.controller(lambda name, **k: self.clicks.append(name) or True))
        state.read_portal = lambda: (contamination, inside)
        state.enter_plaguelands = lambda: self.clicks.append("enter") or let_in
        return state

    def test_rift_goes_back_only_to_the_plaguelands(self, _):
        for inside in (True, False):
            state = self.rift_state(300, inside)
            self.rift = True
            state.execute()
            self.assertEqual(self.clicks, ["hero_title.png"])
            self.assertEqual(state.controller.rift_return_at is not None, inside)

    def test_return_from_the_rift(self, _):
        for contamination, let_in, clicks, waiting in ((300, True, ["enter"], False), (300, False, ["enter"], True), (20, True, [], False)):
            state = self.rift_state(contamination, False, let_in)
            state.controller.rift_return_at = 1.0
            state.execute()
            self.assertEqual((self.clicks, state.controller.rift_return_at is not None), (clicks, waiting))
        state = self.rift_state(300, False, let_in=False)
        for _ in range(StateRift.MAX_RETURNS):
            state.controller.rift_return_at = state.controller.rift_return_at or 1.0
            state.execute()
        self.assertIsNone(state.controller.rift_return_at)

    def test_looting_starts_the_rift_once_a_minute(self, _):
        state = StateLooting(self.controller(lambda name, **k: False))
        self.rift = True
        state.enter()
        state.execute()
        state.execute()
        self.assertEqual(self.states, ["STATE_RIFT"])


if __name__ == "__main__":
    unittest.main()
