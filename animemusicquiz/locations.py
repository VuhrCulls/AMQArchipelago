from __future__ import annotations

from typing import TYPE_CHECKING, Dict

from BaseClasses import Location

if TYPE_CHECKING:
    from .world import AMQWorld

MAX_QUIZ_COUNT = 20

LOCATION_NAME_TO_ID: Dict[str, int] = {
    "Victory": 90000000,
}

class OFFSET:
    SONG_SANITY = 10000000
    STATIC_SCORE = 20000000 ## add 100000 per quiz index
    ALGORITHM_SCORE = 30000000 ## add 100000 per quiz index
    COMBINED_QUIZ = 60000000
    VICTORY = 90000000

for i in range(1, 101):
    ## Song Sanity
    LOCATION_NAME_TO_ID[f"{i}% Unique Songs Correct"] = OFFSET.SONG_SANITY + i

for i in range(1, MAX_QUIZ_COUNT + 1):
    for num in range(1, 251):
        ## High Score Locations
        LOCATION_NAME_TO_ID[f"Static Quiz {i} High Score ({num})"] = num + OFFSET.STATIC_SCORE + (100000 * i)
        LOCATION_NAME_TO_ID[f"Combined Quiz High Score ({num})"] = num + OFFSET.COMBINED_QUIZ
    for num in range(1, 101):
        ## Algorithm Quizzes only go up to 100
        LOCATION_NAME_TO_ID[f"Algorithm Quiz {i} High Score ({num})"] = num + OFFSET.ALGORITHM_SCORE + (100000 * i)

class AMQLocation(Location):
    game = "Anime Music Quiz"