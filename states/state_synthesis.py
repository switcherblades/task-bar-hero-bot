"""State for synthesizing items and protecting against deadlocks."""
import time
import sys
import os

# Ensure we can import from the parent directory when running/testing locally
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state_machine import BotState, Controller
import config

class StateSynthesis(BotState):
    """Synthesis state: tries to free stash space via synthesis, detects deadlocks."""
    
    def __init__(self, controller: Controller):
        super().__init__(controller)

    def enter(self):
        self.controller.ui.update_status("Synthesizing")
        print("Entered Synthesis State: Attempting to synthesize items to clear stash space.")

    def synthesize_category(self, category_name: str) -> bool:
        """
        Attempts to synthesize items for a specific category.
        
        Args:
            category_name (str): The filename of the category to click.
            
        Returns:
            bool: True if synthesis was successful, False if it failed.
        """
        print(f"Synthesizing category: {category_name}...")
        
        # Locate and click the category dropdown menu
        if self.controller.vision.find_and_click('dropdown_btn.png', confidence=config.CONFIDENCE):
            time.sleep(0.3)
        else:
            print("Error: Could not find dropdown menu ('dropdown_btn.png'). Synthesis aborted.")
            return False
            
        # Locate and click the specific category_name (e.g., 'cat_equipment.png')
        if self.controller.vision.find_and_click(category_name, confidence=config.CONFIDENCE):
            time.sleep(0.3)
        else:
            print(f"Warning: Could not find category '{category_name}'. Proceeding anyway.")

        # Capped so a synthesis that never consumes its items cannot loop forever
        for _ in range(config.MAX_SYNTHESIS_PER_CATEGORY):
            # Locate and click 'auto_fill_btn.png'
            if self.controller.vision.find_and_click('auto_fill_btn.png', confidence=config.CONFIDENCE):
                time.sleep(0.5)
            else:
                print("Warning: Could not find 'auto_fill_btn.png'. Breaking loop.")
                break
                
            # 9-Slot Verification Check
            if self.controller.vision.cube_count() != 9:
                print("Not enough items (9 slots not full). Synthesis exhausted for this category.")
                # Click back arrow to cancel
                if self.controller.vision.find_and_click('back_arrow_btn.png', confidence=config.CONFIDENCE):
                    time.sleep(0.5)
                break
            else:
                print("9 slots are full. Proceeding with synthesis.")
                # Click synthesize button
                if self.controller.vision.find_and_click('synthesize_blue_btn.png', confidence=config.CONFIDENCE):
                    # Wait 2.0 seconds for the synthesis animation to complete
                    time.sleep(2.0)
                    
                    # Navigate back from the result screen to clear it
                    print("Synthesis complete. Navigating back to clear result screen...")
                    # A slow animation may still hide the arrow
                    for _ in range(10):
                        if self.controller.vision.find_and_click('back_arrow_btn.png', confidence=config.CONFIDENCE):
                            time.sleep(0.5)
                            break
                        time.sleep(0.3)
                else:
                    print("Warning: Could not find 'synthesize_blue_btn.png'. Breaking loop.")
                    if self.controller.vision.find_and_click('back_arrow_btn.png', confidence=config.CONFIDENCE):
                        time.sleep(0.5)
                    break
        
        return True

    def open_cube(self) -> bool:
        """Opens the cube if another panel took its place. False if it cannot be opened."""
        if self.controller.vision.cube_count() is not None:
            return True
        print("Cube is closed. Opening it...")
        self.controller.vision.find_and_click('cube_icon.png', confidence=0.9)
        time.sleep(1.0)
        return self.controller.vision.cube_count() is not None

    def ensure_level_range(self):
        """Ensures that the correct level range (Lv.80_90) is selected."""
        print("Checking if correct level range is selected...")
        
        # Check if the correct level is already selected
        if self.controller.vision.is_image_present('level_80_90_selected.png', confidence=config.CONFIDENCE):
            print("Correct level range (Lv.80_90) is already selected.")
            return
            
        print("Incorrect level range detected. Attempting to select Lv.80_90...")
        
        # Attempt to find and click the dropdown arrow
        if self.controller.vision.find_and_click('level_dropdown_arrow.png', confidence=config.CONFIDENCE):
            time.sleep(0.3)
            
            # Attempt to find and click the specific list item
            if self.controller.vision.find_and_click('level_80_90_item.png', confidence=config.CONFIDENCE):
                time.sleep(0.3)
                print("Successfully selected Lv.80_90 level range.")
            else:
                print("Warning: Could not find 'level_80_90_item.png' in the dropdown.")
        else:
            print("Warning: Could not find 'level_dropdown_arrow.png'.")

    def execute(self):
        if self.open_cube():
            # 0. Ensure the correct level range is selected first
            self.ensure_level_range()
            
            # 1. Synthesize equipment until exhausted
            print("Starting synthesis for equipment...")
            self.synthesize_category('cat_equipment.png')
            
            # 2. Synthesize materials until exhausted
            print("Starting synthesis for materials...")
            self.synthesize_category('cat_materials.png')
        else:
            print("Error: Could not open the cube. Skipping synthesis.")
        
        # 3. Always return to LOOTING after Synthesis state finishes
        print("Synthesis cycle complete. Returning to LOOTING priority.")
        self.controller.maintenance_mode = False
        self.controller.change_state("STATE_LOOTING")

    def exit(self):
        print("Exiting Synthesis State.")
