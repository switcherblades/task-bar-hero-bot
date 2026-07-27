"""State for farming (looting) and monitoring inventory."""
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

class StateLooting(BotState):
    """Looting state: finds chests and checks if inventory is full."""
    
    def __init__(self, controller: Controller):
        super().__init__(controller)
        self.last_inventory_check_time = 0.0
        # Inventory check interval between 2 to 3 seconds
        self.inventory_check_interval = 2.5 
        self.last_action_time = time.time()
        self.last_maintenance_time = time.time()
        self.last_hard_click_time = time.time()
        self.next_hard_click_interval = random.randint(300, 600)

    def enter(self):
        self.controller.ui.update_status("Looting")
        logging.info("Entered Looting State: Starting to farm chests.")

    def execute(self):
        current_time = time.time()
        
        # 1. Farming: Search for and click chests
        clicked_blue = self.controller.vision.find_and_click('blue_chest.png', confidence=config.CONFIDENCE)
        clicked_brown = self.controller.vision.find_and_click('brown_chest.png', confidence=config.CONFIDENCE)
        
        if clicked_blue or clicked_brown:
            self.last_action_time = current_time
            
        # Anti-AFK Check
        if current_time - self.last_action_time > 45:
            logging.info("Anti-AFK wake up triggered.")
            pyautogui.moveRel(0, 5)
            pyautogui.moveRel(0, -5)
            pyautogui.press('shift')
            self.last_action_time = current_time
            
        # Hard UI Click Anti-AFK Check
        if current_time - self.last_hard_click_time > self.next_hard_click_interval:
            logging.info("Performing hard UI click to keep game engine awake.")
            self.controller.vision.find_and_click('hero_title.png', confidence=0.8)
            self.last_hard_click_time = current_time
            self.next_hard_click_interval = random.randint(300, 600)
            
        if current_time - self.last_maintenance_time > 3600:
            logging.info("Starting hourly maintenance cycle.")
            self.controller.maintenance_mode = True
            self.last_maintenance_time = current_time
            self.controller.change_state("STATE_STASHING")
            return
        
        # 2. Inventory Monitoring: Non-blocking periodic check
        if current_time - self.last_inventory_check_time >= self.inventory_check_interval:
            self.last_inventory_check_time = current_time
            
            # 3. Full Inventory Trigger
            # Calculate the central third of the screen
            screen_w, screen_h = pyautogui.size()
            center_region = (int(screen_w * 0.33), 0, int(screen_w * 0.33), screen_h)

            # Check if the empty slot is still visible within the central region
            is_empty_slot_present = self.controller.vision.is_image_present(
                'hero_row3_last_slot_empty.png', 
                confidence=config.CONFIDENCE,
                region=center_region
            )
            
            # 4. State Transition
            # If the empty slot is NOT present, it means an item is occupying it.
            if not is_empty_slot_present:
                logging.info("Inventory appears to be full (last slot occupied).")
                # Trigger transition to the Stashing state.
                # Note: Depending on your Controller's exact implementation of change_state, 
                # you might pass a string (as in the prompt example) or instantiate the state class directly.
                self.controller.change_state("STATE_STASHING")

        # Throttle CPU usage
        time.sleep(0.2)

    def exit(self):
        logging.info("Exiting Looting State: Finished farming.")
