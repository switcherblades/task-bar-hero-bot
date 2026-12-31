"""State for entering a Shining Rift and coming back from it."""
import logging
import time

import config
from states.state_plague import StatePlague


class StateRift(StatePlague):
    """Enters the rift. The game returns the heroes to the last normal stage, so the bot takes them back to the Plaguelands."""

    MAX_RETURNS = 5

    def __init__(self, controller):
        super().__init__(controller)
        self.returns = 0

    def enter(self):
        self.controller.ui.update_status("Shining Rift")

    def execute(self):
        if self.controller.vision.rift_ready():
            self.enter_rift()
        elif self.controller.rift_return_at:
            self.return_to_plaguelands()
        self.controller.change_state("STATE_LOOTING")

    def enter_rift(self):
        portal = self.read_portal()
        # A second rift can come while the heroes are still waiting to go back
        if (portal and portal[1]) or self.controller.rift_return_at:
            self.controller.rift_return_at = time.time() + config.RIFT_RETURN_DELAY
            self.returns = 0
        logging.info("Entering a Shining Rift.")
        self.controller.vision.find_and_click('hero_title.png', confidence=0.9, offset_x=-159, offset_y=540)
        self.controller.vision.move_away()

    def return_to_plaguelands(self):
        self.returns += 1
        portal = self.read_portal()
        if portal:
            contamination, inside = portal
            if inside or contamination < config.PLAGUE_LEAVE_AT or self.enter_plaguelands():
                self.controller.rift_return_at = None
                return
        if self.returns >= self.MAX_RETURNS:
            logging.warning("Could not go back to the Plaguelands after the rift.")
            self.controller.rift_return_at = None
        else:
            self.controller.rift_return_at = time.time() + 60
