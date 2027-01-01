"""State Machine framework for the bot."""
from abc import ABC, abstractmethod
from typing import Optional
from vision_engine import VisionManager
from ui_overlay import OverlayUI
import config
import logging
import time

class BotState(ABC):
    """Abstract base class for all bot states."""
    
    def __init__(self, controller: 'Controller'):
        """
        Initialize the state with a reference to the controller.
        
        Args:
            controller (Controller): The main bot controller.
        """
        self.controller = controller

    @abstractmethod
    def enter(self):
        """Called when entering the state."""
        pass

    @abstractmethod
    def execute(self):
        """Called repeatedly while the state is active."""
        pass

    @abstractmethod
    def exit(self):
        """Called when exiting the state."""
        pass

class Controller:
    """Manages the current active state, VisionManager, and OverlayUI."""
    
    def __init__(self):
        """Initialize the Controller and its components."""
        self.vision = VisionManager()
        self.ui = OverlayUI()
        self.current_state: Optional[BotState] = None
        self.state_factory = {}
        self.maintenance_mode = False
        self.rift_return_at = None  # when to go back to the Plaguelands after a rift
        self.plague_retry_at = None  # when to repeat a contamination check that could not read the portal
        
        self.ui.update_status("Controller Ready")

    def register_state(self, state_name: str, state_instance: BotState):
        """
        Registers a state instance in the factory for string-based transitions.
        """
        self.state_factory[state_name] = state_instance

    def change_state(self, new_state):
        """
        Changes the active state of the bot.
        
        Args:
            new_state (BotState | str): The new state instance or registered state string.
        """
        if self.current_state is not None:
            self.current_state.exit()
            
        if isinstance(new_state, str):
            resolved_state = self.state_factory.get(new_state)
            if resolved_state is None:
                logging.error(f"State '{new_state}' not found in factory mapping.")
                return
            self.current_state = resolved_state
        else:
            self.current_state = new_state
            
        if self.current_state is not None:
            self.current_state.enter()

    def pause_bot(self):
        """Pauses the bot by updating the main module's pause flag."""
        import sys
        if 'main' in sys.modules:
            sys.modules['main'].is_paused = True
        else:
            import __main__
            if hasattr(__main__, 'is_paused'):
                __main__.is_paused = True
        logging.info("Bot has been paused by the Controller.")

    def tick(self):
        """Calls the execute method of the active state."""
        if self.current_state is not None:
            self.current_state.execute()
        else:
            # Keep UI responsive if no state is running
            self.ui.root.update()
            time.sleep(config.DELAY_BETWEEN_ACTIONS)

        # Tiny safety sleep to prevent CPU pinning
        time.sleep(0.01)

    def shutdown(self):
        """Shuts down the controller and its components."""
        if self.current_state:
            self.current_state.exit()
        self.ui.destroy()
