"""State for managing the stash and offloading inventory."""
import time
import sys
import os

# Ensure we can import from the parent directory when running/testing locally
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state_machine import BotState, Controller
import config

class StateStashing(BotState):
    """Stashing state: offloads items to stash tabs and checks capacity."""
    
    def __init__(self, controller: Controller):
        super().__init__(controller)

    def enter(self):
        self.controller.ui.update_status("Stashing")
        print("Entered Stashing State: Preparing to offload inventory.")

    def process_tab(self, tab_image_name: str):
        """
        Helper method to process a single stash tab.
        Attempts to select the tab, sort it, and stash all items.
        
        Args:
            tab_image_name (str): The filename of the tab to click.
        """
        print(f"Processing {tab_image_name}...")
        
        # 1. Click the tab (grayscale enabled to ignore brown vs orange background, 0.7 confidence for small text)
        if self.controller.vision.find_and_click(tab_image_name, confidence=0.7, grayscale=True):
            # Increased delay to allow the UI to fully render the stash contents
            time.sleep(0.5)
        else:
            print(f"Warning: Could not find or click tab '{tab_image_name}'. Proceeding anyway.")
            
        # 2. Click the sort button
        if self.controller.vision.find_and_click('sort_btn.png', confidence=0.8):
            time.sleep(0.3)
        else:
            print("Warning: Could not find or click 'sort_btn.png'. Proceeding anyway.")
            
        # 3. Click the stash all button
        if self.controller.vision.find_and_click('stash_all_btn.png', confidence=0.8):
            time.sleep(0.5)
        else:
            print("Warning: Could not find or click 'stash_all_btn.png'. Proceeding anyway.")

    def lock_valuable_items(self):
        """
        Dynamically loads images from images/materials_to_lock/ and alt-clicks them
        to lock them before they get stashed or synthesized.
        """
        import glob
        lock_dir = os.path.join(self.controller.vision.image_dir, 'materials_to_lock')
        if not os.path.exists(lock_dir):
            print(f"Directory {lock_dir} does not exist. Skipping item locking.")
            return

        # Fetch all .png files
        images_to_lock = glob.glob(os.path.join(lock_dir, '*.png'))
        if not images_to_lock:
            print(f"No images found in {lock_dir}. Skipping item locking.")
            return

        print(f"Starting to lock {len(images_to_lock)} valuable item types...")
        
        for image_path in images_to_lock:
            print(f"Locking instances of {os.path.basename(image_path)}...")
            # Keep alt-clicking until no more unlocked instances of this item are found
            while True:
                success = self.controller.vision.find_and_alt_click(image_path, confidence=0.8)
                if success:
                    # Give UI time to render the padlock before scanning again
                    time.sleep(0.3)
                else:
                    break

    def execute(self):
        # Lock valuable items first before moving them to stash
        self.lock_valuable_items()
        
        # Sequentially process all seven tabs
        for i in range(1, 8):
            self.process_tab(f'tab_{i}.png')
            
        # Capacity Check on the 3rd tab
        print("Checking stash capacity in tab 3...")
        is_space_available = self.controller.vision.is_image_present(
            'stash_tab3_mid_slot_empty.png', 
            confidence=0.9
        )
        
        # State Transition based on capacity
        if self.controller.maintenance_mode:
            print("Maintenance mode active. Forcing synthesis.")
            self.controller.change_state("STATE_SYNTHESIS")
        elif is_space_available:
            print("Stash has free space. Returning to looting.")
            self.controller.change_state("STATE_LOOTING")
        else:
            print("Stash is filling up (mid slot occupied). Moving to synthesis.")
            self.controller.change_state("STATE_SYNTHESIS")

    def exit(self):
        print("Exiting Stashing State: Stash management complete.")
