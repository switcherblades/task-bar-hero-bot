"""Vision Engine for the bot."""
import pyautogui
import cv2
import numpy as np
import logging
import os
import sys
import time
import config
from functools import cache
from typing import Optional, Tuple

class BotInterrupted(Exception):
    """Raised when the user pauses or exits the bot while a state is still working."""

@cache
def _x_display():
    """One connection for the whole run: python-xlib never frees all the memory of a closed one."""
    from Xlib.display import Display
    return Display()

def game_region() -> Optional[Tuple[int, int, int, int]]:
    """Returns the game window as (left, top, width, height), or None if it is not open."""
    if not sys.platform.startswith('linux'):
        for window in pyautogui.getWindowsWithTitle(config.GAME_TITLE):
            if window.title == config.GAME_TITLE:
                return (window.left, window.top, window.width, window.height)
        return None

    display = _x_display()
    root = display.screen().root
    clients = root.get_full_property(display.intern_atom('_NET_CLIENT_LIST'), 0)
    # The virtual screen of game_view.py has no window manager, hence no client list
    windows = [display.create_resource_object('window', i) for i in clients.value] if clients else root.query_tree().children
    for window in windows:
        if window.get_wm_name() == config.GAME_TITLE:
            size = window.get_geometry()
            corner = root.translate_coords(window, 0, 0)
            return (corner.x, corner.y, size.width, size.height)
    return None

def item_grade(slot: np.ndarray) -> str:
    """Names the background colour of an item from the edge of its slot (RGB). 'unknown' if it is not clear."""
    hsv = cv2.cvtColor(slot, cv2.COLOR_RGB2HSV).astype(int)
    edge = np.concatenate([hsv[2:5, 2:34].reshape(-1, 3), hsv[2:34, 2:5].reshape(-1, 3), hsv[2:34, 31:34].reshape(-1, 3)])
    hue, saturation, value = edge.T
    vivid = (saturation > 140) & (value > 70)
    shares = {name: np.mean(vivid & (abs(hue - middle) <= 4)) for name, middle in
              {'red': 0, 'orange': 14, 'green': 50, 'blue': 106, 'purple': 141, 'pink': 169}.items()}
    shares['gray'] = np.mean((saturation < 20) & (value > 35) & (value < 55))
    shares['white'] = np.mean((saturation < 90) & (value > 140))
    second, best = sorted(shares, key=shares.get)[-2:]
    return best if shares[best] >= 0.25 and shares[best] >= 2 * shares[second] else 'unknown'

class VisionManager:
    """Manages screen scanning and clicking operations."""
    
    def __init__(self, image_dir: str = 'images/'):
        """
        Initialize the VisionManager.
        
        Args:
            image_dir (str): Directory containing the template images.
        """
        self.image_dir = image_dir
        # Checked before every search and click, so F8/F9 work in the middle of a long state
        self.interrupted = lambda: False
        # Ensure PyAutoGUI has failsafe enabled (moving mouse to corner raises Exception)
        pyautogui.FAILSAFE = True
        
        self.debug_dir = 'debug/'
        if config.DEBUG_MODE and not os.path.exists(self.debug_dir):
            os.makedirs(self.debug_dir)

    def _draw_debug_box(self, box, image_name: str):
        """Draws a bounding box on a screenshot and saves it if DEBUG_MODE is True."""
        if not config.DEBUG_MODE:
            return
            
        try:
            # Capture full screen
            screenshot = pyautogui.screenshot()
            
            # Convert RGB to BGR format for OpenCV
            frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
            # Unpack the PyAutoGUI Box
            left, top, width, height = box
            
            # Draw a bright green rectangle
            cv2.rectangle(frame, (int(left), int(top)), (int(left + width), int(top + height)), (0, 255, 0), 2)
            
            # Add a text label above the box
            cv2.putText(frame, f"Match: {image_name}", (int(left), int(top) - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        
            # Save the image (overwrites to prevent disk bloat)
            debug_path = os.path.join(self.debug_dir, "latest_match_debug.jpg")
            cv2.imwrite(debug_path, frame)
        except Exception as e:
            logging.error(f"Debug image rendering failed: {e}")

    def _stop_if_interrupted(self):
        if self.interrupted():
            raise BotInterrupted()

    def _locate(self, image_path: str, confidence: float, grayscale: bool = False) -> Optional[Tuple[int, int, int, int]]:
        """Returns the best match as (left, top, width, height), or None if it scores below confidence."""
        self._stop_if_interrupted()
        region = game_region()
        if region is None:
            return None
        left, top = max(region[0], 0), max(region[1], 0)
        # locateOnScreen returns the first match, which confuses look-alikes such as the stash tab numbers
        template = cv2.imread(image_path)
        if template is None:
            raise FileNotFoundError(image_path)
        screen = np.array(pyautogui.screenshot())[top:region[1] + region[3], left:region[0] + region[2]]
        screen = cv2.cvtColor(screen, cv2.COLOR_RGB2BGR)
        if grayscale:
            template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            screen = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED))
        if score < confidence:
            return None
        height, width = template.shape[:2]
        return (left + x, top + y, width, height)

    def find_and_click(self, image_name: str, confidence: Optional[float] = None, offset_x: int = 0, offset_y: int = 0, grayscale: bool = False) -> bool:
        """
        Searches for the template, clicks its center with optional offsets.
        
        Args:
            image_name (str): The filename of the image template.
            confidence (Optional[float]): Confidence threshold for matching. Uses config default if None.
            offset_x (int): X offset from the center of the image.
            offset_y (int): Y offset from the center of the image.
            grayscale (bool): If True, converts image to grayscale before matching (helps with color variations).
            
        Returns:
            bool: True if found and clicked, False otherwise.
        """
        if confidence is None:
            confidence = config.CONFIDENCE
            
        image_path = f"{self.image_dir}{image_name}"
        try:
            box = self._locate(image_path, confidence, grayscale)
            if box is not None:
                self._draw_debug_box(box, image_name)
                
                # Get the center of the bounding box
                center_x, center_y = pyautogui.center(box)
                self._stop_if_interrupted()
                # Added duration to humanize click and ensure game engine registers it
                pyautogui.click(center_x + offset_x, center_y + offset_y, duration=0.15)
                return True
            return False
        except (BotInterrupted, pyautogui.FailSafeException):
            raise
        except Exception as e:
            logging.error(f"Error finding image {image_name}: {e}")
            return False

    def is_image_present(self, image_name: str, confidence: Optional[float] = None, grayscale: bool = False) -> bool:
        """
        Checks if the image is currently on the screen.
        
        Args:
            image_name (str): The filename of the image template.
            confidence (Optional[float]): Confidence threshold for matching. Uses config default if None.
            grayscale (bool): If True, converts image to grayscale before matching (helps with color variations).
            
        Returns:
            bool: True if image is present, False otherwise.
        """
        if confidence is None:
            confidence = config.CONFIDENCE
            
        image_path = f"{self.image_dir}{image_name}"
        try:
            box = self._locate(image_path, confidence, grayscale)
            if box is not None:
                self._draw_debug_box(box, image_name)
                return True
            return False
        except (BotInterrupted, pyautogui.FailSafeException):
            raise
        except Exception as e:
            logging.error(f"Error finding image {image_name}: {e}")
            return False

    def _read_slots(self, title: str, offset_x: int, offset_y: int, columns: int, rows: int) -> Optional[list]:
        """Images of the taken slots in a grid at a fixed offset from a panel title. None if the panel is not visible."""
        box = self._locate(f"{self.image_dir}{title}", 0.9)
        if box is None:
            return None
        # Slots are 40 px apart; the middle of an empty one is almost black (max 72, items 229+)
        area = (box[0] + offset_x, box[1] + offset_y, 40 * columns, 40 * rows)
        grid = np.array(pyautogui.screenshot(region=area).convert('RGB'))
        slots = [grid[y:y + 36, x:x + 36] for y in range(0, 40 * rows, 40) for x in range(0, 40 * columns, 40)]
        return [slot for slot in slots if slot[4:33, 4:33].max() > 150]

    def inventory_count(self) -> Optional[int]:
        """Number of items in the 21 inventory slots, or None if the hero panel is not visible."""
        slots = self._read_slots('hero_title.png', -94, 202, 7, 3)
        return None if slots is None else len(slots)

    def cube_count(self) -> Optional[int]:
        """Number of items in the 9 cube slots, or None if the cube is not open."""
        slots = self._read_slots('cube_title.png', -21, 122, 3, 3)
        return None if slots is None else len(slots)

    def cube_grades(self) -> Optional[list]:
        """Colour of each item in the cube, or None if the cube is not open."""
        slots = self._read_slots('cube_title.png', -21, 122, 3, 3)
        return None if slots is None else [item_grade(slot) for slot in slots]

    def contamination(self) -> Optional[int]:
        """Contamination from the bar in the portal's Plaguelands tab, or None if the bar is not visible."""
        box = self._locate(f"{self.image_dir}portal_title.png", 0.9)
        if box is None:
            return None
        # One row of the bar above its text: 257 px long at 500
        row = np.array(pyautogui.screenshot(region=(box[0] - 84, box[1] + 377, 264, 1)).convert('RGB'))[0].astype(int)
        filled = np.flatnonzero(row[:, 2] > row[:, 1] + 30)
        return round(int(filled[-1]) * 500 / 257) if len(filled) else None

    def rift_ready(self) -> bool:
        """Whether the Shining Rift lightning is on the left of the battle. It is animated, so its colour is checked."""
        box = self._locate(f"{self.image_dir}hero_title.png", 0.9)
        if box is None:
            return False
        for attempt in range(5):  # over 1.6 s, so that passing yellow damage numbers do not count
            if attempt:
                time.sleep(0.4)
            core = np.array(pyautogui.screenshot(region=(box[0] - 120, box[1] + 543, 10, 19)).convert('RGB')).astype(int)
            red, green, blue = core[..., 0], core[..., 1], core[..., 2]
            share = np.mean((red > 200) & (green > 120) & (blue < green - 20) | (red > 240) & (green > 240) & (blue > 150))
            # The lightning gives 0.69-0.83, a battle up to 0.14, a white flash between stages 1.0
            if not 0.6 < share < 0.95:
                return False
        return True

    def move_away(self):
        """Moves the mouse to the empty top of the game: a stage tooltip covers half of the panels."""
        self._stop_if_interrupted()
        region = game_region()
        if region is not None:
            pyautogui.moveTo(region[0] + region[2] // 2, region[1] + 120)

    def scroll_up(self, title: str, offset_x: int, offset_y: int):
        """Scrolls to the top with the mouse at an offset from the centre of a panel title."""
        box = self._locate(f"{self.image_dir}{title}", 0.9)
        if box is not None:
            x, y = pyautogui.center(box)
            pyautogui.moveTo(x + offset_x, y + offset_y)
            for _ in range(12):
                pyautogui.scroll(1)
                time.sleep(0.05)

    def close_popups(self) -> bool:
        """Closes the known windows that block the game. Never confirms a window it does not recognise."""
        return (self.find_and_click('offline_rewards.png', confidence=0.9, offset_y=264)
                or self.find_and_click('server_error.png', confidence=0.9, offset_y=105))
