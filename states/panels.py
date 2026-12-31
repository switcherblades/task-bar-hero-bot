"""Opening the game's right-hand panels. Offsets are from the centre of the panel title."""
import time

SYNTHESIS = ('synthesis_header.png', 69)
CORROSION = ('corrosion_header.png', 122)


def open_cube(vision) -> bool:
    """Opens the cube if another panel took its place. False if it cannot be opened."""
    for _ in range(2):  # the game sometimes misses a click
        if vision.cube_count() is not None:
            return True
        print("Cube is closed. Opening it...")
        vision.find_and_click('cube_icon.png', confidence=0.9)
        time.sleep(1.0)
    return vision.cube_count() is not None


def select_recipe(vision, recipe) -> bool:
    """Chooses a cube recipe from the list. False if the game did not switch to it."""
    header, item_y = recipe
    if vision.is_image_present(header, confidence=0.9):
        return True
    vision.find_and_click('cube_title.png', confidence=0.9, offset_x=-56, offset_y=42)
    time.sleep(0.5)
    vision.find_and_click('cube_title.png', confidence=0.9, offset_x=-42, offset_y=item_y)
    time.sleep(0.7)
    return vision.is_image_present(header, confidence=0.9)


def open_portal(vision) -> bool:
    """Opens the portal. False if it cannot be opened or is not set to Torment."""
    for _ in range(2):  # the game sometimes misses a click
        if vision.is_image_present('portal_title.png', confidence=0.9):
            break
        vision.find_and_click('portal_icon.png', confidence=0.9)
        time.sleep(1.0)
    return (vision.is_image_present('portal_title.png', confidence=0.9)
            and vision.is_image_present('torment.png', confidence=0.9))
