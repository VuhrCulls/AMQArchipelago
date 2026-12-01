from dataclasses import dataclass
from Options import Choice, OptionGroup, PerGameCommonOptions, Range, Toggle, OptionSet
from .AMQSongLibrary import OPTION_LIST


###########################
## Randomization Options ##
###########################

class YearRangeMin(Range):
    """
    - Lower bound of years songs can be chosen from
    """
    display_name = "Vintage Range Minimum"
    range_start = 1924
    range_end = 2026
    default = 1924

class YearRangeMax(Range):
    """
    - Upper bound of years songs can be chosen from
    """
    display_name = "Vintage Range Maximum"
    range_start = 1924
    range_end = 2026
    default = 2026

class SongTypes(OptionSet):
    """
    - Choose song types that can be added to the song pool.
    - Currently available options: "OP", "ED", "IN".
    """
    display_name = "Included Song Types"
    valid_keys = ["OP", "ED", "IN"]
    default = ["OP", "ED", "IN"]

class Rebroadcasts(Toggle):
    """
    - Songs labeled as 'Rebroadcast' will be added to the song pool
    """
    display_name = "Include Rebroadcast Songs"

class Dubs(Toggle):
    """
    - Songs labeled as 'Dub' will be added to the song pool
    """
    display_name = "Include Dub Songs"
    
class SongCategories(OptionSet):
    """
    - Choose song categories that can be added to the song pool.
    - Currently available options:
    - "Standard", "Chanting", "Instrumental", "Character", "Unknown".
    """
    display_name = "Included Song Categories"
    valid_keys = ["Standard", "Chanting", "Instrumental", "Character", "Unknown"]
    default = ["Standard", "Chanting", "Instrumental", "Character", "Unknown"]

class AnimeCategories(OptionSet):
    """
    - Choose anime categories that can be added to the song pool
    - Currently available options: "TV", "OVA", "ONA", "Special", "Movie"
    """
    display_name = "Included Anime Categories"
    valid_keys = ["TV", "OVA", "ONA", "Special", "Movie"]
    default = ["TV", "OVA", "ONA", "Special", "Movie"]



##################
## Quiz Options ##
##################

class ProgressiveQuizzes(Toggle):
    """
    - Quizzes must be found before they can be selected to play.
    - Songs from a quiz will not play in the final quiz until that quiz is unlocked
    """
    display_name = "Progressive Quizzes"
    
class ProgressiveSongs(Toggle):
    """
    - Quiz Songs must be found before they can appear in any quizzes.
    """
    display_name = "Progressive Songs"
    
class StartingSongs(Range):
    """
    - How many songs you start with across all generated quizzes.
    - Only used with ProgressiveSongs
    """
    display_name = "Starting Song Pool"
    range_start = 1
    range_end = 10
    default = 1

class QuizCount(Range):
    """
    - How many quizzes to answer from.
    """
    display_name = "Quiz Count"
    range_start = 1
    range_end = 20
    default = 3

class QuizSongMin(Range):
    """
    - How many songs are required in each quiz's song pool to be randomly rolled.
    - Refer to 'option_count.txt' for a full list of options and their song counts.
    """
    display_name = "Minimum Quiz Song Count"
    range_start = 1
    range_end = 250
    default = 20

class QuizSongMax(Range):
    """
    - The maximum song count a quiz can have.
    - Does not affect quiz randomization.
    """
    display_name = "Maximum Quiz Song Count"
    range_start = 1
    range_end = 250
    default = 20

#TODO: move this to randomization option group
class RandomQuizTypes(OptionSet):
    """
    - Choose quiz categories that can be randomized
    - Currently available options: "Artist", "Composer", "Random"
    """
    display_name = "Random Quiz Types"
    valid_keys = ["Artist", "Composer", "Random"]
    default = ["Artist", "Composer", "Random"]

class QuizSelection(OptionSet):
    """
    These quizzes will be guaranteed to show up as part of your required goal.
    - 3 Categories currently: Artist, Composer, Random.
    - Format as "Artist: Maaya Sakamoto"
    - Full Random or with modifiers below:
    - Song Types: OP, ED, IN, OP/ED, OP/IN, ED/IN
    - Random song type and/or year: format as "Random: ED", "Random: 1999", "Random: 1999 ED/IN"
    - A full list of options can be found in the options.txt file or with a search on anisongdb.com
    """
    display_name = "Include Quiz Type"
    valid_keys = {option for option in OPTION_LIST.keys()}
    default = ["Artist: Maaya Sakamoto", "Composer: Rasmus Faber", "Random", "Random: 1999", "Random: EDs", "Random: 1999 EDs"]
    
class FinalQuizUnlock(Range):
    """
    - What percentage of quizzes needed to be cleared to unlock the Final Quiz, rounded up.
    - If set to 0, will be unlocked at the very start.
    """
    display_name = "Final Quiz Unlock Conditions (%)"
    range_start = 0
    range_end = 100
    default = 0

class QuizClear(Range):
    """
    - What percentage correct needed to clear a quiz
    - Will do nothing if FinalQuizUnlock is set to 0.
    """
    display_name = "Quiz Clear Percentage"
    range_start = 50
    range_end = 100
    default = 70

class FinalQuizSongCount(Range):
    """
    - How many songs total in final (goal) quiz
    - The Final Quiz's song selection is a combination of every song
    - generated by your individual quizzes.
    """
    display_name = "Final Quiz Song Pool"
    range_start = 20
    range_end = 250
    default = 100

class FinalQuizGoal(Range):
    """
    - What percentage correct needed in Final Quiz to goal.
    - [BUG] Duplicate songs are not accounted for, beware of setting this too close to 100
    """
    display_name = "Final Quiz Goal Percentage"
    range_start = 50
    range_end = 100
    default = 70
    
class SongSanity(Range):
    """
    - Unique song corrects are checks.
    - Does not include 
    """
    display_name = "Song Sanity"
    range_start = 0
    range_end = 1000
    default = 100

class GuessTime(Range):
    """
    - Guess Time per song.
    - Unchangeable in normal AMQ settings, be careful setting this too low.
    """
    display_name = "Guess Time"
    range_start = 1
    range_end = 60
    default = 20

class Traps(Range):
    """
    - Traps Percentage
    - Includes user-submitted traps
    """
    display_name = "Traps Percentage"
    range_start = 0
    range_end = 100
    default = 10

amq_option_group = [
    OptionGroup("Quiz Choice", [
        ProgressiveQuizzes,
        ProgressiveSongs,
        StartingSongs,
        QuizCount,
        QuizSongMin,
        QuizSongMax
    ]),
    OptionGroup("Clear Settings", [
        FinalQuizUnlock,
        QuizClear,
        FinalQuizSongCount,
        FinalQuizGoal
    ]),
    OptionGroup("Randomization Options", [
        RandomQuizTypes,
        QuizSelection,
        YearRangeMin,
        YearRangeMax,
        SongTypes,
        SongCategories,
        AnimeCategories,
        Rebroadcasts,
        Dubs        
    ]),
    OptionGroup("Other Settings", [
        SongSanity,
        GuessTime,
        Traps
    ]),
]

@dataclass
class AMQOptions(PerGameCommonOptions):
    year_min: YearRangeMin
    year_max: YearRangeMax
    song_types: SongTypes
    song_categories: SongCategories
    anime_categories: AnimeCategories
    rebroadcasts: Rebroadcasts
    dubs: Dubs
    quiz_number: QuizCount
    progressive_quizzes: ProgressiveQuizzes
    progressive_songs: ProgressiveSongs
    starting_song_count: StartingSongs
    random_quiz_types: RandomQuizTypes
    include_quiz_types: QuizSelection
    quiz_song_min: QuizSongMin
    quiz_song_max: QuizSongMax
    quiz_goal: QuizClear
    final_quiz_unlock: FinalQuizUnlock
    final_quiz_song_count: FinalQuizSongCount
    final_quiz_goal: FinalQuizGoal
    song_sanity_count: SongSanity
    guess_time: GuessTime
    traps_percentage: Traps


