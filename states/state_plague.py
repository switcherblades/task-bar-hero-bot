"""State for switching between the Plaguelands and Torment 3-9."""
import logging
import math
import time

import config
from state_machine import BotState
from states.panels import CORROSION, SYNTHESIS, open_cube, open_portal, select_recipe


class StatePlague(BotState):
    """Tops up contamination with the cube's Corrosion recipe and picks the stage it is enough for."""

    MAX_RETRIES = 5

    def __init__(self, controller):
        super().__init__(controller)
        self.failures = 0

    def enter(self):
        self.controller.ui.update_status("Plaguelands")

    def read_portal(self):
        """Returns (contamination, whether the heroes are in the Plaguelands), or None if it cannot be read."""
        vision = self.controller.vision
        if not open_portal(vision):
            return None
        vision.find_and_click('portal_title.png', confidence=0.9, offset_x=67, offset_y=81)
        time.sleep(0.7)
        contamination = vision.contamination()
        if contamination is None:
            return None
        # The marker is replaced by a flag while the heroes are there
        return contamination, not vision.is_image_present('plague_node.png', confidence=0.97)

    def corrode(self, missing: int):
        """Burns the materials Auto Fill offers, never equipment, until the missing contamination is made up or one is not of an allowed grade."""
        vision = self.controller.vision
        if not (open_cube(vision) and select_recipe(vision, CORROSION)):
            logging.warning("Could not open Corrosion.")
            return
        vision.move_away()
        time.sleep(0.5)
        vision.find_and_click('dropdown_btn.png', confidence=0.9)
        time.sleep(0.5)
        vision.find_and_click('cat_materials.png', confidence=0.9)
        time.sleep(0.5)
        # Without this check a missed click would leave equipment in the fill
        if not vision.is_image_present('autofill_materials.png', confidence=0.95):
            logging.warning("Could not set Corrosion to materials only.")
            select_recipe(vision, SYNTHESIS)
            return
        for _ in range(min(config.MAX_CORROSIONS, math.ceil(missing / config.CORROSION_GAIN))):
            vision.find_and_click('cube_title.png', confidence=0.9, offset_x=-62, offset_y=266)  # Auto Fill
            time.sleep(0.7)
            grades = vision.cube_grades()
            if not grades:
                logging.info("Nothing left for Corrosion.")
                break
            allowed = all(grade in config.CORROSION_GRADES for grade in grades)
            burned = allowed and vision.find_and_click('corrode_btn.png', confidence=0.95)
            logging.info(f"Corrosion of {grades}: {'done' if burned else 'cancelled'}.")
            if not burned:
                vision.find_and_click('back_arrow_btn.png', confidence=config.CONFIDENCE)
                time.sleep(0.5)
                break
            for _ in range(20):  # the items disappear one by one, which takes a few seconds
                time.sleep(0.5)
                if vision.cube_count() == 0:
                    break
            else:
                logging.warning("Corrosion did not finish.")
                break
        select_recipe(vision, SYNTHESIS)

    def execute(self):
        portal = self.read_portal()
        target = self.controller.ui.plague_target()
        if portal and portal[0] < target:
            self.corrode(target - portal[0])
            portal = self.read_portal()
        self.failures = self.failures + 1 if portal is None else 0
        self.controller.plague_retry_at = time.time() + 60 if 0 < self.failures <= self.MAX_RETRIES else None
        if portal is None:
            logging.warning("Could not read the portal. Staying on this stage.")
            if self.failures > self.MAX_RETRIES:
                self.failures = 0
        else:
            self.choose_stage(*portal)
            self.controller.vision.move_away()
        self.controller.change_state("STATE_LOOTING")

    def enter_plaguelands(self) -> bool:
        """Clicks the marker in the open portal. False if the game did not let the heroes in."""
        vision = self.controller.vision
        if not vision.find_and_click('plague_node.png', confidence=0.97):
            return False
        vision.move_away()
        time.sleep(1.0)
        # The game refuses to let the heroes back in for a while after they leave
        if vision.is_image_present('plague_node.png', confidence=0.97):
            logging.warning("The game did not let us into the Plaguelands. Trying again later.")
            return False
        logging.info("Entered the Plaguelands.")
        return True

    def choose_stage(self, contamination: int, inside: bool):
        vision = self.controller.vision
        logging.info(f"Contamination {contamination}, {'in' if inside else 'outside'} the Plaguelands.")
        if contamination >= (config.PLAGUE_LEAVE_AT if inside else self.controller.ui.plague_target()):
            if not inside:
                self.enter_plaguelands()
            return
        vision.find_and_click('portal_title.png', confidence=0.9, offset_x=11, offset_y=81)  # Act 3
        time.sleep(0.7)
        vision.scroll_up('portal_title.png', 0, 240)
        time.sleep(0.5)
        # The label turns green, and no longer matches, when the heroes are already there
        if vision.find_and_click('stage_3_9.png', confidence=0.98, offset_x=-33, offset_y=-2):
            logging.info("Going to Torment 3-9.")

    def exit(self):
        pass
