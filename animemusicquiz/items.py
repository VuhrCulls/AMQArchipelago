from __future__ import annotations
from typing import TYPE_CHECKING, Dict, Optional

from BaseClasses import Item, ItemClassification

if TYPE_CHECKING:
    from .world import AMQWorld

MAX_QUIZ_COUNT = 20 ## theoretical max at 99 static + 99 algorithm

class OFFSET:
    STATIC_QUIZ = 10000
    ALGORITHM_QUIZ = 20000
    FILLER = 70000000
    TRAPS = 80000000
    VICTORY = 90000000

static_song_items: Dict[str, int] = {}
algorithm_song_items: Dict[str, int] = {}
static_quiz_items: Dict[str, int] = {}
algorithm_quiz_items: Dict[str, int] = {}
victory_items: Dict[str, int] = {
    "Victory": OFFSET.VICTORY
}

# TODO: move some of these to useful_items
# ==> also unused rn
progressive_setting_items: Dict[str, int] = {
    "Progressive Vintage (Lower)": 1,
    "Progressive Vintage (Upper)": 2,
    "Progressive Song Difficulty (Lower)": 3,
    "Progressive Song Difficulty (Upper)": 4,
    "Progressive Song Type": 5,
    "Openings": 6,
    "Endings": 7,
    "Inserts": 8,
    "Progressive Song Category": 9,
    "Standard Songs": 10,
    "Instrumental Songs": 11,
    "Chanting Songs": 12,
    "Character Songs": 13,
    "Progressive Anime Category": 14,
    "TV Anime Songs": 15,
    "OVA Anime Songs": 16,
    "ONA Anime Songs": 17,
    "Movie Anime Songs": 18,
    "Special Anime Songs": 19,
    "Progressive Sample Point (Upper)": 20,
    "Progressive Sample Point (Lower)": 21,
    "Rebroadcast Songs": 22,
    "Dub Songs": 23,
    "Progressive Song Count": 24,
    "Progressive Guess Mode": 25,
    "Tiny Video Guess Mode": 26,
    "Blur Video Guess Mode": 27,
    "Multiple Choice Answering": 28,
}

# TODO: move this somewhere else?
algorithm_quiz_name_to_id: Dict[str, int] = {
    "Genre: Action": 1,
    "Genre: Adventure": 2,
    "Genre: Comedy": 3,
    "Genre: Drama": 4,
    "Genre: Ecchi": 5,
    "Genre: Fantasy": 6,
    "Genre: Horror": 7,
    "Genre: Mahou Shoujo": 8,
    "Genre: Mecha": 9,
    "Genre: Music": 10,
    "Genre: Mystery": 11,
    "Genre: Psychological": 12,
    "Genre: Romance": 13,
    "Genre: Sci-Fi": 14,
    "Genre: Slice of Life": 15,
    "Genre: Sports": 16,
    "Genre: Supernatural": 17,
    "Genre: Thriller": 18,
    "Watched": 19,
}

for i in range(1, MAX_QUIZ_COUNT + 1):
    for j in range (1, 100):
        static_song_items[f"Static Quiz {i} Song{'s' if j > 1 else ''} ({j})"] = OFFSET.STATIC_QUIZ + (i*100) + j
        algorithm_song_items[f"Algorithm Quiz {i} Song{'s' if j > 1 else ''} ({j})"] = OFFSET.ALGORITHM_QUIZ + (i*100) + j
    static_quiz_items[f"Static Quiz {i} Unlock"] = OFFSET.STATIC_QUIZ + i
    algorithm_quiz_items[f"Algorithm Quiz {i} Unlock"] = OFFSET.ALGORITHM_QUIZ + (i*100)

# TODO: could make a list of every amq skin so filler is less boring
filler_items: Dict[str, int] = {
    "100 Notes": OFFSET.FILLER + 1,
    ## "Trap Amnesty": OFFSET.FILLER + 2, changed to useful_items
    "100 XP": OFFSET.FILLER + 3,
}

useful_items: Dict[str, int] = {
    "Trap Amnesty": OFFSET.FILLER + 2,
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

ITEM_NAME_TO_ID: Dict[str, int] = static_song_items | algorithm_song_items | static_quiz_items | algorithm_quiz_items | filler_items | useful_items | trap_items | victory_items

class AMQFixedItem(Item):
    game: str = "Anime Music Quiz"

    def __init__(self, name: str, classification: ItemClassification, code: Optional[int], player: int) -> None:
        super().__init__(name, classification, code, player)

class AMQSongItem(Item):
    game: str = "Anime Music Quiz"

    def __init__(self, name: str, player: int, code:Optional[int]) -> None:
        super().__init__(name, ItemClassification.progression, code, player)

