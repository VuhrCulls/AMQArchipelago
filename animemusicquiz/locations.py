from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Location

if TYPE_CHECKING:
    from .world import AMQWorld

MAX_QUIZ_COUNT = 20
MAX_SONG_SANITY = 1000

LOCATION_NAME_TO_ID: Dict[str, int] = {
    "Victory": 90000000,
}

class OFFSET:
    SONG_SANITY = 10000000
    HIGH_SCORE = 20000000 ## add 100000 per quiz index
    FINAL_QUIZ = 60000000
    VICTORY = 90000000

for i in range(1, MAX_SONG_SANITY + 1):
    ## Song Sanity
    LOCATION_NAME_TO_ID[f"{i} Unique Songs Correct"] = OFFSET.SONG_SANITY + i

for i in range(1, MAX_QUIZ_COUNT + 1):
    for num in range(1, 251):
        ## High Score Locations
        LOCATION_NAME_TO_ID[f"Quiz {i} High Score - {num}"] = num + OFFSET.HIGH_SCORE + (100000 * i)
        LOCATION_NAME_TO_ID[f"Final Quiz High Score - {num}"] = num + OFFSET.FINAL_QUIZ

class AMQLocation(Location):
    game = "Anime Music Quiz"