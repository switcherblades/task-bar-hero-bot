"""Vision Engine for the bot."""
import pyautogui
import cv2
import numpy as np
import os
import config
from typing import Optional, Tuple

class VisionManager:
    """Manages screen scanning and clicking operations."""
    
    def __init__(self, image_dir: str = 'images/'):
        """
        Initialize the VisionManager.
        
        Args:
            image_dir (str): Directory containing the template images.
        """
        self.image_dir = image_dir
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
            print(f"Debug image rendering failed: {e}")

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
            box = pyautogui.locateOnScreen(image_path, confidence=confidence, grayscale=grayscale)
            if box is not None:
                self._draw_debug_box(box, image_name)
                
                # Get the center of the bounding box
                center_x, center_y = pyautogui.center(box)
                # Added duration to humanize click and ensure game engine registers it
                pyautogui.click(center_x + offset_x, center_y + offset_y, duration=0.15)
                return True
            return False
        except pyautogui.ImageNotFoundException:
            return False
        except Exception as e:
            print(f"Error finding image {image_name}: {e}")
            return False

    def find_and_alt_click(self, image_path: str, confidence: float = 0.8, grayscale: bool = False, region: Optional[Tuple[int, int, int, int]] = None) -> bool:
        """
        Searches for the template by path, then holds ALT and clicks its center.
        Does NOT automatically prepend self.image_dir to image_path.
        """
        try:
            box = pyautogui.locateOnScreen(image_path, confidence=confidence, grayscale=grayscale, region=region)
            if box is not None:
                self._draw_debug_box(box, os.path.basename(image_path))
                
                # Get the center of the bounding box
                center_x, center_y = pyautogui.center(box)
                try:
                    pyautogui.keyDown('alt')
                    pyautogui.click(center_x, center_y, duration=0.15)
                finally:
                    pyautogui.keyUp('alt')
                return True
            return False
        except pyautogui.ImageNotFoundException:
            return False
        except Exception as e:
            print(f"Error finding/alt-clicking image {image_path}: {e}")
            return False

    def is_image_present(self, image_name: str, confidence: Optional[float] = None, grayscale: bool = False, region: Optional[Tuple[int, int, int, int]] = None) -> bool:
        """
        Checks if the image is currently on the screen.
        
        Args:
            image_name (str): The filename of the image template.
            confidence (Optional[float]): Confidence threshold for matching. Uses config default if None.
            grayscale (bool): If True, converts image to grayscale before matching (helps with color variations).
            region (Optional[Tuple[int, int, int, int]]): The region to search in (left, top, width, height).
            
        Returns:
            bool: True if image is present, False otherwise.
        """
        if confidence is None:
            confidence = config.CONFIDENCE
            
        image_path = f"{self.image_dir}{image_name}"
        try:
            box = pyautogui.locateOnScreen(image_path, confidence=confidence, grayscale=grayscale, region=region)
            if box is not None:
                self._draw_debug_box(box, image_name)
                return True
            return False
        except pyautogui.ImageNotFoundException:
            return False
        except Exception as e:
            print(f"Error finding image {image_name}: {e}")
            return False
