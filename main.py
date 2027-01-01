"""Application entry point for the game automation bot."""
import os
import time
import sys
import logging
import traceback
import config

if sys.platform.startswith('linux'):
    import x11_hotkeys as keyboard
else:
    import keyboard

if '--virtual' in sys.argv:
    # After the hotkeys module, which listens on the user's screen, and before pyautogui, which connects at once
    os.environ['DISPLAY'] = config.VIRTUAL_SCREEN

import pyautogui
from state_machine import Controller, BotState
from ui_overlay import OverlayUI
from vision_engine import BotInterrupted
from states.state_looting import StateLooting
from states.state_stashing import StateStashing
from states.state_synthesis import StateSynthesis
from states.state_plague import StatePlague
from states.state_rift import StateRift

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

# Global flags
is_paused = True
is_running = True

# Failsafe: Move mouse to any corner of the screen to abort the script
pyautogui.FAILSAFE = True

def setup_hotkeys(ui):
    """Sets up global hotkeys for pausing and exiting the bot. The button in the status window pauses too, closing it exits."""
    
    def toggle_pause():
        global is_paused
        is_paused = not is_paused
        logging.info(f"Bot {'paused' if is_paused else 'resumed'}.")

    def hard_exit():
        global is_running
        is_running = False
        logging.info("Exiting bot...")

    keyboard.add_hotkey('F8', toggle_pause)
    keyboard.add_hotkey('F9', hard_exit)
    ui.pause_button.config(command=toggle_pause)
    ui.root.protocol('WM_DELETE_WINDOW', hard_exit)
    logging.info("Hotkeys setup: F8 (Start/Pause), F9 (Exit)")

class IdleState(BotState):
    """A simple idle state for when the bot is initialized but not doing anything."""
    
    def enter(self):
        self.controller.ui.update_status("Idle")
        logging.info("Entered Idle State")

    def execute(self):
        # We can perform background checks or just idle here
        time.sleep(config.DELAY_BETWEEN_ACTIONS)

    def exit(self):
        logging.info("Exiting Idle State")

def run_bot():
    """Main thread function to run the bot loop."""
    global is_paused, is_running
    
    logging.info("Initializing Bot Framework...")
    controller = Controller()
    
    # Initialize and register states
    controller.register_state("STATE_LOOTING", StateLooting(controller))
    controller.register_state("STATE_STASHING", StateStashing(controller))
    controller.register_state("STATE_SYNTHESIS", StateSynthesis(controller))
    controller.register_state("STATE_PLAGUE", StatePlague(controller))
    controller.register_state("STATE_RIFT", StateRift(controller))
    
    # Set an initial idle state
    initial_state = IdleState(controller)
    controller.change_state(initial_state)
    
    setup_hotkeys(controller.ui)

    def interrupted():
        controller.ui.root.update()
        return is_paused or not is_running

    controller.vision.interrupted = interrupted
    
    logging.info("Bot initialized. Press F8 to start.")
    controller.ui.show_paused(True)
    controller.ui.update_status("Paused (Press F8)")
    
    was_paused = True
    
    try:
        while is_running:
            # We must call update on the UI to keep the Tkinter window responsive
            controller.ui.root.update()
            
            if not is_paused:
                # Thread-safe edge detection for unpausing
                if was_paused:
                    was_paused = False
                    controller.ui.show_paused(False)
                    # Empty the inventory first: it may already be full
                    controller.change_state("STATE_STASHING")
                    
                # Normal execution tick
                try:
                    controller.tick()
                except BotInterrupted:
                    continue
                time.sleep(config.DELAY_BETWEEN_ACTIONS)
            else:
                was_paused = True
                # Maintain the paused status on UI
                if controller.ui.status_label.cget("text") != "Status: Paused (Press F8)":
                    controller.ui.show_paused(True)
                    controller.ui.update_status("Paused (Press F8)")
                time.sleep(0.1) # Short sleep to prevent high CPU usage when paused
                
    except KeyboardInterrupt:
        logging.info("Keyboard interrupt received.")
    finally:
        logging.info("Shutting down controller...")
        controller.shutdown()
        keyboard.unhook_all()

def main():
    while True:
        try:
            # Ensure global flags are reset for a clean start
            global is_paused, is_running
            is_paused = True
            is_running = True
            
            run_bot()
            
            # If run_bot exits normally (e.g., F9 pressed), break the supervisor loop
            break
            
        except Exception as e:
            logging.exception("Bot crashed with an error:")
            logging.info("Cleaning up hotkeys before restart...")
            keyboard.unhook_all()
            logging.info("Restarting bot in 5 seconds...")
            time.sleep(5)

if __name__ == "__main__":
    main()
