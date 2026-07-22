"""State for farming (looting) and monitoring inventory."""
import time
import sys
import os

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

    def enter(self):
        self.controller.ui.update_status("Looting")
        print("Entered Looting State: Starting to farm chests.")

    def execute(self):
        # 1. Farming: Search for and click chests
        self.controller.vision.find_and_click('blue_chest.png', confidence=config.CONFIDENCE)
        self.controller.vision.find_and_click('brown_chest.png', confidence=config.CONFIDENCE)
        
        # 2. Inventory Monitoring: Non-blocking periodic check
        current_time = time.time()
        if current_time - self.last_inventory_check_time >= self.inventory_check_interval:
            self.last_inventory_check_time = current_time
            
            # 3. Full Inventory Trigger
            # Check if the empty slot is still visible
            is_empty_slot_present = self.controller.vision.is_image_present(
                'hero_row3_last_slot_empty.png', 
                confidence=config.CONFIDENCE
            )
            
            # 4. State Transition
            # If the empty slot is NOT present, it means an item is occupying it.
            if not is_empty_slot_present:
                print("Inventory appears to be full (last slot occupied).")
                # Trigger transition to the Stashing state.
                # Note: Depending on your Controller's exact implementation of change_state, 
                # you might pass a string (as in the prompt example) or instantiate the state class directly.
                self.controller.change_state("STATE_STASHING")

    def exit(self):
        print("Exiting Looting State: Finished farming.")
