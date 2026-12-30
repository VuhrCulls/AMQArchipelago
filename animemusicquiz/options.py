from dataclasses import dataclass
from Options import Choice, OptionGroup, PerGameCommonOptions, Range, Toggle, OptionSet
from .AMQSongLibrary import STATIC_QUIZ_LIST, ALGORITHM_QUIZ_LIST


##############################
## Song Restriction Options ##
##############################

class YearRangeMin(Range):
    """
    - Lower bound of years all songs can be chosen from
    - Available years: 1924, 1931, 1934, 1959-2026
    """
    display_name = "Vintage Range Minimum"
    range_start = 1924
    range_end = 2026
    default = 1924


class YearRangeMax(Range):
    """
    - Upper bound of years all songs can be chosen from
    - Available years: 1924, 1931, 1934, 1959-2026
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
    - Choose anime categories that can be added to the song pool.
    - Currently available options: "TV", "OVA", "ONA", "Special", "Movie"
    """
    display_name = "Included Anime Categories"
    valid_keys = ["TV", "OVA", "ONA", "Special", "Movie"]
    default = ["TV", "OVA", "ONA", "Special", "Movie"]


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


##########################
## General Quiz Options ##
##########################

class ProgressiveQuizzes(Toggle):
    """
    - Quizzes must be found before they can be selected to play.
    - Songs from a quiz will not play in the combined quiz until that quiz is unlocked.
    """
    display_name = "Progressive Quizzes"


class ProgressiveSongs(Toggle):
    """
    - [Static] Quiz Songs must be found before they can appear in any static quizzes.
    - [Algorithm] Progressive Song Items increase total songs per round.
    """
    display_name = "Progressive Songs"


class SongBundleNumber(Range):
    """
    - With Progressive Songs enabled, number of songs unlocked per item received.
    - Unlike bundles in other APs, there is no variance in songs included
    - (need to figure out how to code that)
    """
    display_name = "Songs Unlocked per Progressive Item"
    range_start = 1
    range_end = 10


class StartingSongs(Range):
    """
    - How many songs you start with across all generated static and algorithm quizzes.
    - Only used with ProgressiveSongs
    """
    display_name = "Starting Song Pool"
    range_start = 1
    range_end = 50
    default = 10


class SongSanity(Range):
    """
    - Unique song corrects are checks. Can be from any enabled quiz type.
    - Sent as a % of the entire generated song pool.
    - Song counts from Algorithm Quizzes are scaled to inputted guess rates.
    - Songs generated because of traps do not count towards this range.
    """
    display_name = "Song Sanity (% Correct)"
    range_start = 0
    range_end = 100
    default = 80


class GuessTime(Range):
    """
    - Guess Time per song.
    - Currently unchangeable in normal AMQ settings, be careful setting this too low.
    """
    display_name = "Guess Time"
    range_start = 1
    range_end = 60
    default = 20


class Traps(Range):
    """
    - What percentage of available checks will be traps
    - Includes user-submitted traps
    - Mostly affects the song list of the following round
    """
    display_name = "Traps Percentage"
    range_start = 0
    range_end = 100
    default = 10


#########################
## Static Quiz Options ##
#########################

class StaticQuizCount(Range):
    """
    - Themed quizzes with a set song pool.
    - Hit enough songs in a single round to clear.
    - Please have at least one quiz between static and algorithm.

    """
    display_name = "Static Quiz Count"
    range_start = 0
    range_end = 20
    default = 3


class StaticQuizChecks(Range):
    """
    - High score cutoff for checks sent per quiz.
    - Scores above this percentage of songs per round will not have checks associated with them.
    """
    display_name = "Static Quiz Score Limit"
    range_start = 50
    range_end = 100
    default = 100


class StaticQuizClear(Range):
    """
    - What percentage correct needed to clear a quiz.
    - Will do nothing if both CombinedQuizUnlock and StaticQuizVictory are set to 0.
    """
    display_name = "Static Quiz Clear Percentage"
    range_start = 50
    range_end = 100
    default = 70


class StaticQuizVictory(Range):
    """
    - What percentage of static quizzes needed to earn a victory conditions.
    - If set to 0, static quizzes will not have a victory condition tied to its completion.
    - Multiple victory conditions can be enabled and all enabled conditions must be met to goal.
    """
    display_name = "Static Quiz Goal Condition"
    range_start = 0
    range_end = 100
    default = 70


class RandomStaticTypes(OptionSet):
    """
    - Choose static quiz categories that can be randomized
    - Currently available options: "Artist", "Composer", "Random"
    """
    display_name = "Random Static Quiz Types"
    valid_keys = ["Artist", "Composer", "Random"]
    default = ["Artist", "Composer", "Random"]


class StaticQuizSongMin(Range):
    """
    - How many songs are required in each quiz's song pool to be randomly rolled.
    - Refer to 'option_count.txt' for a full list of options and their song counts.
    """
    display_name = "Randomized Static Quiz Minimum Song Count"
    range_start = 1
    range_end = 250
    default = 20


class StaticQuizMax(Range):
    """
    - The maximum song count a static quiz can have.
    - Does not affect quiz randomization.
    """
    display_name = "Maximum Static Quiz Song Count"
    range_start = 1
    range_end = 250
    default = 20


class StaticQuizSelection(OptionSet):
    """
    - These quizzes will be guaranteed to show up.
    - 5 Categories currently: Artist, Composer, Random, Genre, Watched.
    - Format as "Artist: Maaya Sakamoto"
    - Full Random or with modifiers below:
    - Song Types: OP, ED, IN, OP/ED, OP/IN, ED/IN
    - Random song type and/or year: format as "Random: ED", "Random: 1999", "Random: 1999 ED/IN"
    - Genre format as "Genre: Slice of Life"
    - A full list of options can be found in the options.txt file or with a search on anisongdb.com
    """
    display_name = "Include Static Quiz"
    valid_keys = {option for option in STATIC_QUIZ_LIST.keys()}
    default = ["Artist: Maaya Sakamoto", "Composer: Rasmus Faber", "Random", "Random: 1999", "Random: EDs",
               "Random: 1999 EDs"]


############################
## Algorithm Quiz Options ##
############################

# TODO: new algorithm quiz type: heavily restricted song pool that eases up as more setting items are received.
# -> the initial idea for this quiz type
class AlgorithmQuizCount(Range):
    """
    - Themed quizzes with variable song pools, changing every round.
    - Hit enough songs in a single round to clear.
    - WARNING: some of these quiz song pools are in the tens of thousands.
    - Please have at least one quiz between static and algorithm.
    """
    display_name = "Algorithm Quiz Count"
    range_start = 0
    range_end = 20
    default = 3


class RandomGuessRate(Range):
    """
    - Estimated player guess rate on Random 0-100 FL
    - Will scale target scores needed to send checks across all genre and tag quizzes.
    - If AlgorithmQuizVictory is enabled, will also scale its victory conditions.
    - Set high at your own risk.
    - Will do nothing if both CombinedQuizUnlock and AlgorithmQuizVictory are set to 0.

    """
    display_name = "Player Guess Rate % [Random 0-100 FL]"
    range_start = 1
    range_end = 100
    default = 25


class WatchedGuessRate(Range):
    """
    - Estimated player list guess rate on Watched 0-100 FL
    - Will scale target scores needed to send checks across all watched quizzes.
    - If AlgorithmQuizVictory is enabled, will also scale its victory conditions.
    - Set high at your own risk.
    - Will do nothing if both CombinedQuizUnlock and AlgorithmQuizVictory are set to 0.
    """
    display_name = "Player Onlist Guess Rate % [Watched 0-100 FL]"
    range_start = 5
    range_end = 100
    default = 70


# TODO: higher than 100? layer algorithm blocks to get to max cq song number of 250
class AlgorithmQuizMax(Range):
    """
    - Max number of songs per round for an algorithm block quiz.
    - Expect larger song pool variance if set low
    - Expect long rounds if set high
    """
    display_name = "Algorithm Quiz Song Target"
    range_start = 50
    range_end = 100
    default = 70


class AlgorithmQuizVictory(Range):
    """
    - What percentage of algorithm quizzes needed to earn a victory conditions.
    - If set to 0, algorithm quizzes will not have a victory condition tied to its completion.
    - Multiple victory conditions can be enabled and all enabled conditions must be met to goal.
    """
    display_name = "Algorithm Quiz Goal Condition"
    range_start = 0
    range_end = 100
    default = 70


class RandomAlgorithmTypes(OptionSet):
    """
    - Choose static quiz categories that can be randomized
    - Currently available options: "Genre", "Watched"
    - TODO: Add Random to this list
    """
    display_name = "Random Algorithm Quiz Types"
    valid_keys = ["Genre", "Watched"]
    default = ["Genre", "Watched"]


# TODO: add these to options.txt
class AlgorithmQuizSelection(OptionSet):
    """
    - These quizzes will be guaranteed to show up.
    - 2 Categories currently: Genre, Watched.
    - Song Types: OP, ED, IN, OP/ED, OP/IN, ED/IN
    - Genre format as "Genre: Slice of Life", "Genre: Comedy OP/ED"
    - Watched format as "Watched", "Watched: ED/IN"
    - A full list of options can be found in the options.txt file or with a search on anisongdb.com
    """
    display_name = "Include Algorithm Quiz"
    valid_keys = {option for option in ALGORITHM_QUIZ_LIST.keys()}
    default = ["Genre: Slice of Life", "Genre: Comedy OP/ED", "Watched", "Watched: ED/IN"]


###########################
## Combined Quiz Options ##
###########################

class CombinedQuizEnable(Toggle):
    """
    - Combine all other enabled quizzes into one massive song pool.
    - From static: all songs from any currently unlocked quizzes are added
    - From algorithm: up to 7 different unlocked quizzes are added as blocks of random songs
    - ==> number of songs set to (progressive songs / unlocked quizzes), up to a maximum of 10
    - Hit enough songs in a single round to clear.
    """
    display_name = "Enable Combined Quiz"


class CombinedQuizChecks(Range):
    """
    - High score cutoff for checks sent in the Combined Quiz.
    - Scores above this percentage of songs per round will not have checks associated with them.
    - [BUG] Duplicate songs are not accounted for, beware of setting this too close to 100
    """
    display_name = "Combined Quiz Score Limit (%)"
    range_start = 1
    range_end = 100
    default = 70


class CombinedQuizUnlock(Range):
    """
    - What percentage of quizzes needed to be cleared to unlock the Combined Quiz, rounded up.
    - If set to 0, will be unlocked at the very start.
    """
    display_name = "Combined Quiz Unlock Conditions (%)"
    range_start = 0
    range_end = 100
    default = 0


class CombinedQuizSongCount(Range):
    """
    - Max number of songs per round in the Combined Quiz
    """
    display_name = "Combined Quiz Song Pool"
    range_start = 20
    range_end = 250
    default = 100


class CombinedQuizGoal(Range):
    """
    - What percentage correct of needed in the Combined Quiz to goal.
    - If set to 0, the combined quiz will not have a victory condition tied to its completion.
    - Multiple victory conditions can be enabled and all enabled conditions must be met to goal.
    - [BUG] Duplicate songs are not accounted for, beware of setting this too close to 100
    """
    display_name = "Combined Quiz Goal Percentage"
    range_start = 0
    range_end = 100
    default = 70


amq_option_group = [
    OptionGroup("Quiz Choice", [
        StaticQuizCount,
        AlgorithmQuizCount,
        ProgressiveQuizzes,
        ProgressiveSongs,
        StartingSongs,
        QuizSongMin,
        QuizSongMax
    ]),
    OptionGroup("Clear Settings", [
        GoalTypes,
        CombinedQuizUnlock,
        QuizClear,
        CombinedQuizSongCount,
        CombinedQuizGoal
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

    progressive_quizzes: ProgressiveQuizzes
    progressive_songs: ProgressiveSongs
    song_bundle_number: SongBundleNumber
    starting_song_count: StartingSongs
    song_sanity_count: SongSanity
    guess_time: GuessTime
    traps_percentage: Traps

    static_quiz_number: StaticQuizCount
    static_quiz_checks: StaticQuizChecks
    static_quiz_clear: StaticQuizClear
    static_quiz_goal: StaticQuizVictory
    random_static_types: RandomStaticTypes
    static_song_min_req: StaticQuizSongMin
    static_song_max: StaticQuizMax
    include_static_quiz: StaticQuizSelection

    algorithm_quiz_number: AlgorithmQuizCount
    random_guess_rate: RandomGuessRate
    watched_guess_rate: WatchedGuessRate
    algorithm_song_max: AlgorithmQuizMax
    algorithm_quiz_goal: AlgorithmQuizVictory
    random_algorithm_types: RandomAlgorithmTypes
    include_algorithm_quiz: AlgorithmQuizSelection

    combined_quiz_enable: CombinedQuizEnable
    combined_quiz_checks: CombinedQuizChecks
    combined_quiz_unlock: CombinedQuizUnlock
    combined_quiz_song_count: CombinedQuizSongCount
    combined_quiz_goal: CombinedQuizGoal



