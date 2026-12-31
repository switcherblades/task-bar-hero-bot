"""State for managing the stash and offloading inventory."""
import time
import sys
import logging
import os

# Ensure we can import from the parent directory when running/testing locally
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state_machine import BotState, Controller
import config
from states.panels import open_stash

class StateStashing(BotState):
    """Stashing state: offloads items to stash tabs and checks capacity."""
    
    def __init__(self, controller: Controller):
        super().__init__(controller)

    def enter(self):
        self.controller.ui.update_status("Stashing")
        logging.info("Entered Stashing State: Preparing to offload inventory.")

    def process_tab(self, tab_image_name: str):
        """
        Helper method to process a single stash tab.
        Attempts to select the tab, sort it, and stash all items.
        
        Args:
            tab_image_name (str): The filename of the tab to click.
        """
        logging.info(f"Processing {tab_image_name}...")
        
        # 1. Click the tab (grayscale enabled to ignore brown vs orange background, 0.7 confidence for small text)
        if self.controller.vision.find_and_click(tab_image_name, confidence=0.7, grayscale=True):
            # Increased delay to allow the UI to fully render the stash contents
            time.sleep(0.5)
        else:
            logging.warning(f"Could not find or click tab '{tab_image_name}'. Proceeding anyway.")
            
        # 2. Click the sort button
        if self.controller.vision.find_and_click('sort_btn.png', confidence=0.8):
            time.sleep(0.3)
        else:
            logging.warning("Could not find or click 'sort_btn.png'. Proceeding anyway.")
            
        # 3. Click the stash all button
        if self.controller.vision.find_and_click('stash_all_btn.png', confidence=0.8):
            time.sleep(0.5)
        else:
            logging.warning("Could not find or click 'stash_all_btn.png'. Proceeding anyway.")

    def execute(self):
        open_stash(self.controller.vision)
        # Go through the tabs until the inventory is empty
        for i in range(1, 8):
            if self.controller.vision.inventory_count() == 0:
                break
            self.process_tab(f'tab_{i}.png')
            
        # Many items left in the inventory after all seven tabs mean the stash is full
        is_space_available = (self.controller.vision.inventory_count() or 0) < config.STASH_AT_ITEMS
        
        # State Transition based on capacity
        if self.controller.maintenance_mode:
            logging.info("Maintenance mode active. Forcing synthesis.")
            self.controller.change_state("STATE_SYNTHESIS")
        elif is_space_available:
            logging.info("Stash has free space. Returning to looting.")
            self.controller.change_state("STATE_LOOTING")
        else:
            logging.info("Stash is full (items left in the inventory). Moving to synthesis.")
            self.controller.change_state("STATE_SYNTHESIS")

    def exit(self):
        logging.info("Exiting Stashing State: Stash management complete.")
