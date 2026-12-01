from __future__ import annotations
from typing import TYPE_CHECKING, Dict, Optional

from BaseClasses import Item, ItemClassification

if TYPE_CHECKING:
    from .world import AMQWorld

MAX_QUIZ_COUNT = 20

class OFFSET:
    QUIZ = 100
    FILLER = 70000000
    TRAPS = 80000000
    VICTORY = 90000000

progressive_song_items: Dict[str, int] = {}
quiz_items: Dict[str, int] = {}
victory_items: Dict[str, int] = {
    "Victory": OFFSET.VICTORY
}

for i in range(1, MAX_QUIZ_COUNT + 1):
    progressive_song_items[f"Progressive Song Unlock (Quiz {i})"] = i
    quiz_items[f"Quiz {i} Unlock"] = OFFSET.QUIZ + i

filler_items: Dict[str, int] = {
    "100 Notes": OFFSET.FILLER + 1,
    ## "Trap Amnesty": OFFSET.FILLER + 2, changed to useful_items
    "100 XP": OFFSET.FILLER + 3,
}

useful_items: Dict[str, int] = {
    "Trap Anmesty": OFFSET.FILLER + 2,
}

trap_items: Dict[str, int] = {
    "Double Speed Trap": OFFSET.TRAPS + 1,
    "VuhrCulls's Trap - UGANDA MUSIC QUIZ": OFFSET.TRAPS + 2,
    "FeyFey's Trap - Idols WOOOO": OFFSET.TRAPS + 3,
    "FeyFey's Trap - VN Artists": OFFSET.TRAPS + 4,
    "2+8s End Sample Trap": OFFSET.TRAPS + 5,
    "Sewim's Trap - ORG": OFFSET.TRAPS + 6,
    "Alice's Trap - Random Chanting": OFFSET.TRAPS + 7,
    "Wyatt's Trap - Random 0-10 Diff": OFFSET.TRAPS + 8,
    "Flato's Trap - Random OP 2020+": OFFSET.TRAPS + 9,
    "VuhrCulls's Trap - Fake Tour Ping": OFFSET.TRAPS + 10,
    "Lightning's Trap - Sora Amamiya Solos + TrySail + TRINITYAiLE": OFFSET.TRAPS + 11,
    "paperyoshi10's Trap - China HaHa": OFFSET.TRAPS + 12
}

ITEM_NAME_TO_ID: Dict[str, int] = progressive_song_items | quiz_items | filler_items | useful_items | trap_items | victory_items

class AMQFixedItem(Item):
    game: str = "Anime Music Quiz"

    def __init__(self, name: str, classification: ItemClassification, code: Optional[int], player: int) -> None:
        super().__init__(name, classification, code, player)

class AMQSongItem(Item):
    game: str = "Anime Music Quiz"

    def __init__(self, name: str, player: int, code:Optional[int]) -> None:
        super().__init__(name, ItemClassification.progression, code, player)

