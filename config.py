"""Configuration settings for the bot."""
from dataclasses import dataclass
from typing import Dict

CONFIDENCE: float = 0.7
DELAY_BETWEEN_ACTIONS: float = 0.3
DEBUG_MODE: bool = True
STASH_AT_ITEMS: int = 15  # stash once this many of the 21 inventory slots are taken
STASH_INTERVAL: int = 600  # seconds of looting before stashing fewer items than that
MIN_STASH_INTERVAL: int = 30  # shortest gap between stash runs, in case the stash cannot take the items
MAX_SYNTHESIS_PER_CATEGORY: int = 50
RIFT_RETURN_DELAY: int = 90  # seconds; the game does not let the heroes back into the Plaguelands sooner
PANEL_CHECK_INTERVAL: int = 10  # seconds between checks that the stash and Synthesis are open
PLAGUELANDS: bool = False  # initial state of the checkbox in the status window
PLAGUE_INTERVAL: int = 1800  # seconds between contamination checks
PLAGUE_ENTER_AT: int = 200  # enter the Plaguelands at this contamination, top it up below it
PLAGUE_LEAVE_AT: int = 50  # leave for Torment 3-9 below this
CORROSION_GRADES = ('gray', 'green', 'blue')  # colours of the materials Corrosion may burn
MAX_CORROSIONS: int = 10  # per check, 9 materials each
VIRTUAL_SCREEN: str = ':9'  # where game_view.py shows the game
# Confidence per chest image. Chests look different in the Plaguelands; at 0.7 those also match hero equipment
CHESTS: Dict[str, float] = {
    'blue_chest.png': CONFIDENCE,
    'brown_chest.png': CONFIDENCE,
    'blue_chest_plague.png': 0.9,
    'brown_chest_plague.png': 0.9,
    'gold_chest.png': 0.9,  # from a Shining Rift
}
GAME_TITLE: str = 'TaskBarHero'  # the bot only looks and clicks inside this window

@dataclass
class Images:
    """Store filenames of template images."""
    BLUE_CHEST: str = 'blue_chest.png'
    HERO_ROW3_LAST_SLOT: str = 'hero_row3_last_slot.png'
    DROPDOWN_BTN: str = 'dropdown_btn.png'
    LEVEL_80_90_SELECTED: str = 'level_80_90_selected.png'
    LEVEL_DROPDOWN_ARROW: str = 'level_dropdown_arrow.png'
    LEVEL_80_90_ITEM: str = 'level_80_90_item.png'
    SORT_BTN: str = 'sort_btn.png'
    STASH_ALL_BTN: str = 'stash_all_btn.png'
    TAB_1: str = 'tab_1.png'
    TAB_2: str = 'tab_2.png'
    TAB_3: str = 'tab_3.png'
    STASH_TAB3_MID_SLOT_EMPTY: str = 'stash_tab3_mid_slot_empty.png'
    CUBE_EMPTY_SLOT: str = 'cube_empty_slot.png'
    # Add other image filenames here

IMAGES: Dict[str, str] = {
    'blue_chest': Images.BLUE_CHEST,
    'hero_row3_last_slot': Images.HERO_ROW3_LAST_SLOT,
    'dropdown_btn': Images.DROPDOWN_BTN,
    'level_80_90_selected': Images.LEVEL_80_90_SELECTED,
    'level_dropdown_arrow': Images.LEVEL_DROPDOWN_ARROW,
    'level_80_90_item': Images.LEVEL_80_90_ITEM,
    'sort_btn': Images.SORT_BTN,
    'stash_all_btn': Images.STASH_ALL_BTN,
    'tab_1': Images.TAB_1,
    'tab_2': Images.TAB_2,
    'tab_3': Images.TAB_3,
    'stash_tab3_mid_slot_empty': Images.STASH_TAB3_MID_SLOT_EMPTY,
    'cube_empty_slot': Images.CUBE_EMPTY_SLOT,
}
