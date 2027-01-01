"""State for farming (looting) and periodically emptying the inventory."""
import time
import sys
import os
import pyautogui
import logging
import random

# Ensure we can import from the parent directory when running/testing locally
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state_machine import BotState, Controller
import config
from states.panels import keep_panels_open

def vary(seconds: float) -> float:
    """A random interval, never longer than the given one, which is known to work."""
    return seconds * random.uniform(0.7, 1)

class StateLooting(BotState):
    """Looting state: finds chests and stashes the inventory on a timer."""
    
    def __init__(self, controller: Controller):
        super().__init__(controller)
        self.last_action_time = time.time()
        self.last_maintenance_time = time.time()
        self.last_plague_check = 0.0
        self.last_plague_target = None
        self.last_rift_time = 0.0
        self.last_hard_click_time = time.time()
        self.next_hard_click_interval = random.randint(300, 600)
        self.next_wake_up_interval = vary(45)
        self.next_maintenance_interval = vary(3600)
        self.next_plague_interval = vary(config.PLAGUE_INTERVAL)

    def enter(self):
        self.last_stash_time = time.time()
        self.next_stash_interval = vary(config.STASH_INTERVAL)
        self.last_panel_check = 0.0
        self.controller.ui.update_status("Looting")
        logging.info("Entered Looting State: Starting to farm chests.")

    def execute(self):
        current_time = time.time()
        
        if self.controller.vision.close_popups():
            logging.info("Closed a popup.")
            time.sleep(0.5)
        
        if current_time - self.last_panel_check >= config.PANEL_CHECK_INTERVAL:
            self.last_panel_check = current_time
            keep_panels_open(self.controller.vision)
        
        # 1. Farming: Search for and click chests
        if any(self.controller.vision.is_image_present(chest, confidence=confidence) for chest, confidence in config.CHESTS.items()):
            time.sleep(random.uniform(*config.CHEST_DELAY))
            for chest, confidence in config.CHESTS.items():  # searched again: the chest may have moved
                if self.controller.vision.find_and_click(chest, confidence=confidence):
                    logging.info(f"Clicked {chest}.")
                    self.last_action_time = current_time
            
        # Anti-AFK Check
        if current_time - self.last_action_time > self.next_wake_up_interval:
            logging.info("Anti-AFK wake up triggered.")
            pyautogui.moveRel(0, 5)
            pyautogui.moveRel(0, -5)
            pyautogui.press('shift')
            self.last_action_time = current_time
            self.next_wake_up_interval = vary(45)
            
        # Hard UI Click Anti-AFK Check
        if current_time - self.last_hard_click_time > self.next_hard_click_interval:
            logging.info("Performing hard UI click to keep game engine awake.")
            self.controller.vision.find_and_click('hero_title.png', confidence=0.8)
            self.last_hard_click_time = current_time
            self.next_hard_click_interval = random.randint(300, 600)
            
        rift_return_at = self.controller.rift_return_at
        rift_ready = current_time - self.last_rift_time > 60 and self.controller.vision.rift_ready()
        if rift_ready or (rift_return_at and current_time >= rift_return_at):
            self.last_rift_time = current_time
            self.controller.change_state("STATE_RIFT")
            return
        
        # Before synthesis, which uses up the same items
        plague_retry_at = self.controller.plague_retry_at
        if not self.controller.ui.plague_enabled():
            self.last_plague_check = 0.0  # check at once when it is switched on
        elif (current_time - self.last_plague_check >= self.next_plague_interval
              or self.controller.ui.plague_target() != self.last_plague_target
              or (plague_retry_at and current_time >= plague_retry_at)):
            self.last_plague_check = current_time
            self.last_plague_target = self.controller.ui.plague_target()
            self.next_plague_interval = vary(config.PLAGUE_INTERVAL)
            self.controller.change_state("STATE_PLAGUE")
            return
        
        if current_time - self.last_maintenance_time > self.next_maintenance_interval:
            logging.info("Starting hourly maintenance cycle.")
            self.controller.maintenance_mode = True
            self.last_maintenance_time = current_time
            self.next_maintenance_interval = vary(3600)
            self.controller.change_state("STATE_STASHING")
            return
        
        # 2. Stash when enough items have piled up, or on a slow timer
        since_stash = current_time - self.last_stash_time
        if since_stash >= config.MIN_STASH_INTERVAL:
            items = self.controller.vision.inventory_count()
            if since_stash >= self.next_stash_interval or (items or 0) >= config.STASH_AT_ITEMS:
                logging.info(f"Time to stash the inventory ({items} items).")
                self.controller.change_state("STATE_STASHING")

        # Throttle CPU usage
        time.sleep(0.2)

    def exit(self):
        logging.info("Exiting Looting State: Finished farming.")
