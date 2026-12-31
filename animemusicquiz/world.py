# from collections.abc import Mapping
from typing import Dict

from dataclasses import asdict

from BaseClasses import ItemClassification, Region, Item
from worlds.AutoWorld import World

from . import items, locations, AMQSongLibrary
from . import options as amq_options
from .options import ProgressiveQuizzes, ProgressiveSongs
from .locations import AMQLocation
from .items import AMQFixedItem, AMQSongItem

from math import floor, ceil
from rule_builder.rules import Has, HasGroup, True_, HasGroupUnique, HasFromList, HasAll, AtLeast
from rule_builder.options import OptionFilter


# TODO: starting block for genre and tag algorithm block quizzes
## -> turning all final quiz names to combined quiz for varying victory conditions

class AMQWorld(World):
    game = "Anime Music Quiz"
    options_dataclass = amq_options.AMQOptions
    options: amq_options.AMQOptions

    item_name_to_id = items.ITEM_NAME_TO_ID
    location_name_to_id = locations.LOCATION_NAME_TO_ID

    item_name_groups = {
        "Progressive Static Songs": {name for name in items.static_song_items.keys()},
        "Progressive Algorithm Songs": {name for name in items.algorithm_song_items.keys()},
        "Progressive Static Quiz": {name for name in items.static_quiz_items.keys()},
        "Progressive Algorithm Quiz": {name for name in items.algorithm_quiz_items.keys()},
        "Filler Items": {name for name in items.filler_items.keys()},
        "Useful Items": {name for name in items.useful_items.keys()},
        "Traps": {name for name in items.trap_items.keys()},
    }

    # TODO: declare all these variables with Typing instead [List, Dict, int, etc]
    ## working variables
    static_quiz_count = {}
    algorithm_quiz_count = {}
    starting_quizzes = []
    included_songs = {}
    location_count: int
    max_quiz_count = 20

    ## variables sent to AMQ
    combined_quiz_song_count: int
    quiz_song_ids = [[] for i in range(max_quiz_count)]  # TODO: better way to initialize this array

    def generate_early(self):
        ## AMQSongLibrary variables
        song_items: Dict[str, SongData]
        option_list: Dict[str, int]
        option_count: Dict[str, int]

        ## Options variables
        random_static_types = list(self.options.random_static_types)
        random_algorithm_types = list(self.options.random_algorithm_types)
        anime_categories = list(self.options.anime_categories)
        song_types = list(self.options.song_types)
        song_categories = list(self.options.song_categories)
        max_song_count = self.options.quiz_song_max.value
        combined_quiz_song_count = self.options.combined_quiz_song_count.value

        ## Clear lists between uses (oops)
        starting_songs = {}
        self.starting_quizzes = [[] for _ in range(0, 2)]  # 0 for static, 1 for algorithm
        self.included_songs = {}
        self.quiz_song_ids = [[] for _ in range(self.max_quiz_count)]
        starting_songs_left: int = 0

        ## Fix yaml errors
        if not random_static_types:
            random_static_types = ["Artist", "Composer", "Random"]
        if not random_algorithm_types:
            random_algorithm_types = ["Genre", "Watched"]
        if not song_types:
            song_types = ["OP", "ED", "IN"]
        if not anime_categories:
            anime_categories = ["TV", "OVA", "ONA", "Special", "Movie"]
        if not song_categories:
            song_categories = ["Standard", "Chanting", "Character", "Instrumental", "Unknown"]

        ## Fix egerod's anime categories
        if "TV" in anime_categories:
            anime_categories.append("Season")
        if "Special" in anime_categories:
            anime_categories.append("TV Special")

        ## Handle Static Quizzes
        if self.options.static_quiz_number > 0:

            ## Generate song list based on option restrictions
            song_items, option_list, option_count = AMQSongLibrary.generate_restricted_songlist(
                self.options.year_min, self.options.year_max, song_types, song_categories, anime_categories,
                self.options.rebroadcasts, self.options.dubs)

            self.static_quiz_count = self.fill_quiz_list(list(self.options.include_static_quiz),
                                                    self.options.static_quiz_number, random_static_types, option_count)

            ## Generate song pool of all static quiz songs
            quiz_songs = [[] for _ in range(len(self.static_quiz_count.keys()))]
            for index, quiz in enumerate(self.static_quiz_count.keys()):
                # print(f"Generating songs for quiz {index}: {quiz}")
                option_selected = option_list[quiz]
                self.included_songs.update({quiz: 0})
                if self.options.progressive_songs:
                    starting_songs.update({quiz: 0})
                quiz_song_type = None
                quiz_year = None
                if "Random: " in quiz:
                    if floor(option_selected / 10) == 0:
                        match option_selected:
                            case 1:
                                quiz_song_type = ["OP"]
                            case 2:
                                quiz_song_type = ["ED"]
                            case 3:
                                quiz_song_type = ["IN"]
                            case 4:
                                quiz_song_type = ["OP", "ED"]
                            case 5:
                                quiz_song_type = ["OP", "IN"]
                            case 6:
                                quiz_song_type = ["ED", "IN"]
                    elif floor(option_selected / 10000) == 0:
                        quiz_year = option_selected
                    elif floor(option_selected / 10000) > 0:
                        match floor(option_selected / 10000):
                            case 1:
                                quiz_song_type = ["OP"]
                            case 2:
                                quiz_song_type = ["ED"]
                            case 3:
                                quiz_song_type = ["IN"]
                            case 4:
                                quiz_song_type = ["OP", "ED"]
                            case 5:
                                quiz_song_type = ["OP", "IN"]
                            case 6:
                                quiz_song_type = ["ED", "IN"]
                        quiz_year = option_selected - floor(option_selected / 10000) * 10000
                # TODO: there's gotta be a better way to code this
                for song_key, songData in song_items.items():
                    if option_selected == 6942067:
                        quiz_songs[index].append((songData.song_id, quiz))
                    elif ((("Artist: " in quiz and songData.artist_id == option_selected)
                           or ("Composer: " in quiz and songData.composer_id == option_selected))
                          and (songData.song_id, quiz) not in quiz_songs[index]):
                        quiz_songs[index].append((songData.song_id, quiz))
                    elif (((quiz_song_type and not quiz_year and songData.song_type in quiz_song_type)
                           or (quiz_year and not quiz_song_type and songData.year == option_selected)
                           or ((quiz_song_type and songData.song_type in quiz_song_type) and (
                                    quiz_year and songData.year == quiz_year)))
                          and "Random: " in quiz
                          and (songData.song_id, quiz) not in quiz_songs[index]):
                        quiz_songs[index].append((songData.song_id, quiz))

            ## Randomize songs within each quiz song list
            for song_list in quiz_songs:
                self.random.shuffle(song_list)

            ## Fill starting songs from all quiz song pools
            if self.options.progressive_songs:
                i = 0
                if self.options.algorithm_quiz_number > 0:
                    starting_songs_left = self.options.starting_song_count.value - self.random.randrange(0, self.options.starting_song_count.value)
                else:
                    starting_song_left = 0
                while i < (self.options.starting_song_count.value - starting_songs_left):
                    random_index = self.random.randrange(0, len(self.static_quiz_count.keys()))
                    if self.static_quiz_count[quiz_songs[random_index][0][1]] < max_song_count and len(
                            quiz_songs[random_index]) > 0:
                        random_song = quiz_songs[random_index].pop()
                        self.quiz_song_ids[random_index].append(random_song[0])
                        starting_songs[0][random_index] += 1
                        self.static_quiz_count[random_song[1]] += 1
                        i += 1

            ## Fill included songs one quiz at a time
            for index, quiz in enumerate(self.static_quiz_count.keys()):
                if self.static_quiz_count[quiz] < max_song_count:
                    for _ in range(self.static_quiz_count[quiz], max_song_count):
                        if len(quiz_songs[index]) <= 0:
                            break
                        self.quiz_song_ids[index].append(quiz_songs[index].pop()[0])
                        self.included_songs[quiz] += 1
                        self.static_quiz_count[quiz] += 1

        ## Handle Algorithm Quizzes
        if self.options.algorithm_quiz_number > 0:
            player_algorithm_quiz = list(self.options.include_algorithm_quiz)

            ## Generate possible quizzes based on option restrictions
            option_count: Dict[str, int] = {}
            for quiz in items.algorithm_quiz_name_to_id.keys():
                option_count[quiz] = 251
                for song_type in song_types:
                    match song_type:
                        case "OP":
                            option_count.update({
                                f"{quiz} OP": 251,
                                f"{quiz} OP/ED": 251,
                                f"{quiz} OP/IN": 251
                            })
                        case "ED":
                            option_count.update({
                                f"{quiz} ED": 251,
                                f"{quiz} OP/ED": 251,
                                f"{quiz} ED/IN": 251
                            })
                        case "IN":
                            option_count.update({
                                f"{quiz} IN": 251,
                                f"{quiz} OP/IN": 251,
                                f"{quiz} ED/IN": 251
                            })

            self.algorithm_quiz_count = self.fill_quiz_list(player_algorithm_quiz, self.options.algorithm_quiz_number,
                                                       random_algorithm_types, option_count)

            ## Fill quiz counts with target scores based on random/watched guess rates
            for k, v in self.algorithm_quiz_count:
                if "Watched" in k:
                    self.algorithm_quiz_count[
                        k] = ceil(self.options.algorithm_song_max * self.options.watched_guess_rate / 100)
                elif "Genre: " in k:
                    self.algorithm_quiz_count[
                        k] = ceil(self.options.algorithm_song_max * self.options.random_guess_rate / 100)

            if self.options.progressive_songs:
                i = 0
                while i < starting_songs_left:
                    random_index = self.random.randrange(0, len(self.algorithm_quiz_count.keys()))
                    starting_songs[1][random_index] += 1
                    i += 1

        ## Updating option values to send to AMQ
        # print(self.static_quiz_count)
        quiz_song_sum = sum(self.static_quiz_count.values(),
                            10 * max(self.algorithm_quiz_count.keys(), 7))  # TODO: options declare
        if combined_quiz_song_count > quiz_song_sum:
            self.combined_quiz_song_count = quiz_song_sum
        else:
            self.combined_quiz_song_count = combined_quiz_song_count

        ## Minus one for combined quiz to make room for victory item
        self.location_count = self.static_quiz_count.values() + (
                    max_song_count * self.algorithm_quiz_count.keys()) + self.combined_quiz_song_count + self.options.song_sanity_count

        ## Prioritize creation of starting songs
        if self.options.progressive_songs:
            for index, count in enumerate(starting_songs[0].values(), 1):
                self.multiworld.push_precollected(
                    self.create_item(f"Static Quiz {index} Song{'s' if count > 1 else ''} ({count})"))
                if self.options.progressive_quizzes:
                    self.multiworld.push_precollected(self.create_item(f"Static Quiz {index} Unlock"))
                    self.starting_quizzes[0].append(index)
            for index, count in enumerate(starting_songs[1].values(), 1):
                self.multiworld.push_precollected(
                    self.create_item(f"Algorithm Quiz {index} Song{'s' if count > 1 else ''} ({count})"))
                if self.options.progressive_quizzes:
                    self.multiworld.push_precollected(self.create_item(f"Algorithm Quiz {index} Unlock"))
                    self.starting_quizzes[1].append(index)

        elif self.options.progressive_quizzes:
            rolled_quiz_type = self.random.randrange(0, 2)
            if rolled_quiz_type == 0:
                i = self.random.randrange(0, len(self.static_quiz_count.keys()) + 1)
                self.multiworld.push_precollected(self.create_item(f"Static Quiz {i} Unlock"))
                self.starting_quizzes[0].append(i)
            else:
                i = self.random.randrange(0, len(self.algorithm_quiz_count.keys()) + 1)
                self.multiworld.push_precollected(self.create_item(f"Algorithm Quiz {i} Unlock"))
                self.starting_quizzes[1].append(i)

    def fill_quiz_list(self, include_quiz, quiz_number, quiz_types, quiz_option_count) -> Dict[str, int]:

        quiz_list = include_quiz
        quiz_count: Dict[str, int] = {}

        ## If not enough quizzes in current list, roll a random quiz type, then add a random quiz of said type
        if len(quiz_list) < quiz_number:
            while len(quiz_list) < quiz_number:
                new_quiz = []
                new_quiz_type = self.random.choice(quiz_types)
                for k, v in quiz_option_count.items():
                    if new_quiz_type in k and v >= self.options.quiz_song_min.value and k not in quiz_list:
                        new_quiz.append(k)
                quiz_list.append(self.random.choice(new_quiz))
                continue

        ## If too many quizzes in include_quiz option, trim down to quiz_number
        elif len(quiz_list) > quiz_number:
            self.random.shuffle(include_quiz)
            quiz_list = include_quiz[:int(quiz_number)]

        # print(sorted(quiz_list, key=str.lower))
        for quiz in sorted(quiz_list, key=str.lower):
            quiz_count[quiz] = 0
        return quiz_count

    def create_item(self, name: str) -> Item:

        if name in items.filler_items:
            return AMQFixedItem(name, ItemClassification.filler, items.filler_items[name], self.player)
        elif name in items.useful_items:
            return AMQFixedItem(name, ItemClassification.useful, items.useful_items[name], self.player)
        elif name in items.trap_items:
            return AMQFixedItem(name, ItemClassification.trap, items.trap_items[name], self.player)
        elif name in items.static_quiz_items:
            return AMQSongItem(name, self.player, items.static_quiz_items[name])
        elif name in items.algorithm_quiz_items:
            return AMQSongItem(name, self.player, items.algorithm_quiz_items[name])
        elif name in items.static_song_items:
            return AMQSongItem(name, self.player, items.static_song_items[name])
        elif name in items.algorithm_song_items:
            return AMQSongItem(name, self.player, items.algorithm_song_items[name])
        else:
            print(f"[!!] Trying to create an item that doesn't exist: {name}")
            return

    def create_items(self) -> None:
        item_count = 0
        progressive_items = []

        ## Static Quiz
        for index, count in enumerate(self.included_songs.values(), 1):
            ## Create Progressive Quiz Items
            if self.options.progressive_quizzes:
                if index not in self.starting_quizzes[0]:
                    self.multiworld.itempool.append(self.create_item(f"Static Quiz {index} Unlock"))
                    progressive_items.append(0)
                    item_count += 1
            ## Create Progressive Song Items
            if self.options.progressive_songs:
                song_count = count
                while song_count > 0:
                    self.multiworld.itempool.append(self.create_item(
                        f"Static Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})"))
                    item_count += 1
                    progressive_items.append(1)
                    song_count -= self.options.song_bundle_number

        ## Algorithm Quiz
        for index in range(1, len(self.algorithm_quiz_count.keys()) + 1):
            ## Create Progressive Quiz Items
            if self.options.progressive_quizzes:
                if index not in self.starting_quizzes[1]:
                    self.multiworld.itempool.append(self.create_item(f"Algorithm Quiz {index} Unlock"))
                    progressive_items.append(2)
                    item_count += 1
            if self.options.progressive_songs:
                song_count = self.options.algorithm_song_max
                while song_count > 0:
                    self.multiworld.itempool.append(self.create_item(
                        f"Algorithm Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})"))
                    progressive_items.append(3)
                    item_count += 1
                    song_count -= self.options.song_bundle_number

        ## Create traps
        trap_count = min(self.location_count - item_count, self.get_trap_count())
        trap_list = [trap for trap in items.trap_items.keys()]
        if trap_count > 0:
            for _ in range(0, trap_count):
                index = self.random.randrange(0, len(trap_list))
                self.multiworld.itempool.append(self.create_item(trap_list[index]))

            item_count += trap_count

        items_left = self.location_count - item_count
        if items_left <= 0:
            return

        ## Create Trap Amnesty items
        # TODO: figure out how many trap amnesty items to make, if it's 1:1 or something else
        amnesty_count = trap_count
        items_left -= amnesty_count
        for _ in range(0, amnesty_count):
            self.multiworld.itempool.append(self.create_item("Trap Anmesty"))

        ## Create filler items
        filler_list = [filler for filler in items.filler_items.keys()]
        if self.options.progressive_songs or self.options.progressive_quizzes:
            filler_count = floor(0.9 * items_left)
            items_left -= filler_count
            for _ in range(0, filler_count):
                index = self.random.randrange(0, len(filler_list))
                self.multiworld.itempool.append(self.create_item(filler_list[index]))

            ## Create a random assortment of extra progressive items
            for i in range(0, items_left):
                random_item = self.random.choice(progressive_items)
                match random_item:
                    case 0:
                        random_index = self.random.randrange(1, len(self.included_songs.keys()) + 1)
                        item = self.create_item(f"Static Quiz {random_index} Unlock")
                    case 1:
                        random_index = self.random.randrange(1, len(self.included_songs.keys()) + 1)
                        item = self.create_item(
                            f"Static Quiz {random_index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})")
                    case 2:
                        random_index = self.random.randrange(1, len(self.algorithm_quiz_count.keys()) + 1)
                        item = self.create_item(f"Algorithm Quiz {random_index} Unlock")
                    case 3:
                        random_index = self.random.randrange(1, len(self.algorithm_quiz_count.keys()) + 1)
                        item = self.create_item(
                            f"Algorithm Quiz {random_index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})")
                item.classification = ItemClassification.useful
                self.multiworld.itempool.append(item)
        else:
            for _ in range(0, items_left):
                index = self.random.randrange(0, len(filler_list))
                self.multiworld.itempool.append(self.create_item(filler_list[index]))

    def create_regions(self) -> None:
        ## Menu + Combined Quiz Area
        menu_region = Region("Menu", self.player, self.multiworld)
        combined_quiz_region = Region("Combined Quiz", self.player, self.multiworld)
        self.multiworld.regions += [menu_region, combined_quiz_region]
        menu_region.connect(combined_quiz_region, "Menu to Combined Quiz")

        ## Individual Quiz Regions
        offset = {}
        for index, region_name in enumerate(self.static_quiz_count.keys(), 1):
            offset.update({region_name: 0})
            quiz_region = Region(f"{region_name}", self.player, self.multiworld)
            self.multiworld.regions += [quiz_region]
            menu_region.connect(quiz_region, f"Menu to {quiz_region}")
            region_rule = Has(
                f"Static Quiz {index} Unlock",
                options=[
                    OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                ],
                filtered_resolution=True
            ) & Has(
                f"Progressive Song Unlock (Static Quiz {index})",
                options=[
                    OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)
                ],
                filtered_resolution=True
            )
            self.set_rule(self.get_entrance(f"Menu to {quiz_region}"), region_rule)
            offset[region_name] = 20000000 + (index * 100000)

        for index, region_name in enumerate(self.algorithm_quiz_count.keys(), 1):
            offset.update({region_name: 0})
            quiz_region = Region(f"{region_name}", self.player, self.multiworld)
            self.multiworld.regions += [quiz_region]
            menu_region.connect(quiz_region, f"Menu to {quiz_region}")
            region_rule = Has(
                f"Algorithm Quiz {index} Unlock",
                options=[
                    OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                ],
                filtered_resolution=True
            ) & Has(
                f"Progressive Song Unlock (Algorithm Quiz {index})",
                options=[
                    OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)
                ],
                filtered_resolution=True
            )
            self.set_rule(self.get_entrance(f"Menu to {quiz_region}"), region_rule)
            offset[region_name] = 30000000 + (index * 100000)

        offset.update({"Victory": 90000000})

        ## Unique Correct Songs % (Sanity)
        # TODO: Fix logic threshold depending only on static song total count
        # --> idk how to rule count math, once I know how to set rules to x count depends on y count, I'll revisit this
        for i in range(1, self.options.song_sanity + 1):
            name = f"{i}% Unique Songs Correct"
            loc = AMQLocation(self.player, name, self.location_name_to_id[name], menu_region)
            static_song_rule = HasGroup(
                "Progressive Static Songs",
                count=min(ceil(i * (sum(self.static_quiz_count.values()) + sum(self.static_quiz_count.values)/len(self.static_quiz_count.keys())) / 100 / self.options.song_bundle_number),
                    ceil(sum(self.static_quiz_count.values()) / self.options.song_bundle_number)),
                options=[
                    OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true),
                    OptionFilter(StaticQuizCount, 0, operator = "gt")
                ],
                filtered_resolution=True
            )
            static_quiz_rule = HasGroup(
                "Progressive Static Quiz",
                count=min(ceil(i / sum(self.static_quiz_count.values()) / len(self.static_quiz_count.keys())) + 1,
                          len(self.static_quiz_count.keys())),
                options=[
                    OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true),
                    OptionFilter(StaticQuizCount, 0, operator = "gt")
                ],
                filtered_resolution=True
            )
            algorithm_song_rule = HasGroup(
                "Progressive Algorithm Songs",
                count=ceil(i / self.options.song_bundle_number),
                options=[
                    OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true),
                    OptionFilter(AlgorithmQuizCount, 0, operator = "gt")
                ],
                filtered_resolution=True
            )
            algorithm_quiz_rule = HasGroup(
                "Progressive Algorithm Quiz",
                count=min(
                    ceil(i / (sum(self.algorithm_quiz_count.values()) / len(self.algorithm_quiz_count.keys()))) + 1,
                    len(self.algorithm_quiz_count.keys())),
                options=[
                    OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true),
                    OptionFilter(AlgorithmQuizCount, 0, operator = "gt")
                ],
                filtered_resolution=True
            )
            combined_rule = static_song_rule & static_quiz_rule | algorithm_quiz_rule & algorithm_song_rule
            self.set_rule(loc, combined_rule)
            menu_region.locations.append(loc)

        ## Static Quiz High Scores
        clear_items = []
        for index, quiz in enumerate(self.static_quiz_count.keys(), 1):
            for i in range(1, self.static_quiz_count[quiz] + 1):
                ## Per-Quiz High Score Locations
                quiz_region = self.get_region(quiz)
                song_rule = Has(
                    f"Static Quiz {index} Unlock",
                    options=[
                        OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                    ],
                    filtered_resolution=True
                ) & Has(
                    f"Static Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})",
                    count=ceil(i / self.options.song_bundle_number),
                    options=[
                        OptionFilter(ProgressiveSongs,
                                     ProgressiveSongs.option_true)
                    ],
                    filtered_resolution=True
                )
                loc2 = AMQLocation(self.player, f"Static Quiz {index} High Score ({i})", offset[quiz] + i, quiz_region)
                self.set_rule(loc2, song_rule)
                quiz_region.locations.append(loc2)
                if (self.options.combined_quiz_unlock > 0 or self.options.static_quiz_goal > 0) and i == ceil(
                        self.static_quiz_count[quiz] * self.options.static_quiz_clear / 100):
                    quiz_region.add_event(f"Static Quiz {index} Goal Reached ({i}/{self.static_quiz_count[quiz]})",
                                          f"Static Quiz {index} Clear", song_rule, AMQLocation, items.AMQFixedItem)
                    clear_items.append(f"Static Quiz {index} Clear")

        ## Algorithm Quiz High Scores
        for index, quiz in enumerate(self.algorithm_quiz_count.keys(), 1):
            if "Genre: " in quiz:
                guess_rate = self.options.random_guess_rate
            elif "Watched" in quiz:
                guess_rate = self.options.watched_guess_rate
            for i in range(1, self.algorithm_quiz_count[quiz] + 1):
                ## Per-Quiz High Score Locations
                quiz_region = self.get_region(quiz)
                song_rule = Has(
                    f"Algorithm Quiz {index} Unlock",
                    options=[
                        OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                    ],
                    filtered_resolution=True
                ) & Has(
                    f"Algorithm Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})",
                    count=ceil(i * 100 / guess_rate / self.options.song_bundle_number),
                    options=[
                        OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)
                    ],
                    filtered_resolution=True
                )
                loc2 = AMQLocation(self.player, f"Algorithm Quiz {index} High Score ({i})", offset[quiz] + i,
                                   quiz_region)
                self.set_rule(loc2, song_rule)
                quiz_region.locations.append(loc2)
                if (self.options.combined_quiz_unlock > 0 or self.options.algorithm_quiz_goal > 0) and i == ceil(
                        self.algorithm_quiz_count[quiz] * self.options.algorithm_quiz_goal / 100):
                    quiz_region.add_event(
                        f"Algorithm Quiz {index} Goal Reached ({i}/{self.algorithm_quiz_count[quiz]})",
                        f"Algorithm Quiz {index} Clear", song_rule, AMQLocation, items.AMQFixedItem)
                    clear_items.append(f"Algorithm Quiz {index} Clear")

        ## Victory Items
        # TODO: StaticQuizVictory
        victory_items = []
        if self.options.static_quiz_goal > 0:
            #TODO: don't worry about this spaghetti code yep
            rule_collection = []
            for index, value in enumerate(self.static_quiz_count.values(), 1):
                quiz_clear_rule = Has(
                    f"Static Quiz {index} Unlock",
                    options = [
                        OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                    ],
                    filtered_resolution=True
                ) & HasGroup(
                    f"Static Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})",
                    count = ceil(value * self.options.static_quiz_clear / 100 / self.options.song_bundle_number),
                    options = [
                        OptionFilter(ProgressiveSongs,
                                     ProgressiveSongs.option_true)
                    ],
                    filtered_resolution=True
                )
                rule_collection.append(quiz_clear_rule)
            
            rule = AtLeast(*rule_collection, count = ceil(len(self.static_quiz_count.keys()) * self.static_quiz_goal / 100)
            menu_region.add_event(
                f"Static Quiz Goal Reached ({len(self.static_quiz_count.keys()) * self.options.static_quiz_goal / 100}/{len(self.static_quiz_count.keys())}",
                f"Victory - Static Quiz", rule, AMQLocation, items.AMQFixedItem)
            victory_items.append(f"Victory - Static Quiz")

        # TODO: change to random/watched grs
        if self.options.algorithm_quiz_goal > 0:
            rule_collection = []
            for index, value in enumerate(self.algorithm_quiz_count.values(), 1):
                quiz_clear_rule = Has(
                    f"Algorithm Quiz {index} Unlock",
                    options=[
                        OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                    ],
                    filtered_resolution=True
                ) & Has(
                    f"Algorithm Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})",
                    count=ceil(value / self.options.song_bundle_number),
                    options=[
                        OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)
                    ],
                    filtered_resolution=True
                )
            rule = HasGroupUnique(
                "Progressive Algorithm Quiz",
                count=ceil(len(self.algorithm_quiz_count.keys()) * self.algorithm_quiz_goal / 100),
                options=[
                    OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)
                ],
                filtered_resolution=True
            ) & Has(
                f"Algorithm Quiz {index} Song{'s' if self.options.song_bundle_number > 1 else ''} ({self.options.song_bundle_number})",
                count=ceil(
                    sum(self.algorithm_quiz_count.values()) * self.algorithm_song_max / self.algorithm_quiz_goal / 100 / self.options.song_bundle_number),
                options=[
                    OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)
                ],
                filtered_resolution=True)
            rule = AtLeast(*rule_collection, count = ceil(len(self.algorithm_quiz_count.keys()) * self.options.algorithm_quiz_goal / 100)
            menu_region.add_event(
                f"Algorithm Quiz Goal Reached ({len(self.algorithm_quiz_count.keys()) * self.options.algorithm_quiz_goal / 100}/{len(self.algorithm_quiz_count.keys())})",
                f"Victory - Algorithm Quiz", rule, AMQLocation, items.AMQFixedItem)
            victory_items.append(f"Victory - Algorithm Quiz")


        ## Combined Quiz Location Creation
        if self.options.combined_quiz_enable:
            if self.options.combined_quiz_unlock > 0:
                clear_items_needed = ceil(len(clear_items) * self.options.combined_quiz_unlock / 100)
                combined_quiz_unlock = HasFromList(*tuple(clear_items), count=clear_items_needed)
            else:
                combined_quiz_unlock = True_()
            combined_quiz_unlock = HasFromList(
                *tuple(clear_items),
                count=ceil(len(clear_items) * self.options.combined_quiz_unlock / 100),
                options=[OptionFilter(CombinedQuizUnlock, 0, operator = "gt")]
                filtered_resolution=True)
            menu_to_combined = self.get_entrance("Menu to Combined Quiz")
            self.set_rule(menu_to_combined, combined_quiz_unlock)
            offset.update({"Combined Quiz": 60000000})
            for i in range(1, self.combined_quiz_song_count + 1):
                loc = AMQLocation(self.player, f"Combined Quiz High Score - {i}", offset["Combined Quiz"] + i,
                                  combined_quiz_region)
                static_quiz_rule = HasGroupUnique(
                    "Progressive Static Quiz",
                    count=min(ceil(i / (sum(self.static_quiz_count.values()) / len(self.static_quiz_count.keys()))) + 1,
                              len(self.static_quiz_count.keys())),
                    options=[OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)], filtered_resolution=True)
                static_song_rule = HasGroup("Progressive Static Songs", count=i,
                                            options=[OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)],
                                            filtered_resolution=True)
                ## i = progressive_quiz * progressive_song
                algorithm_quiz_rule = HasGroupUnique("Progressive Algorithm Quiz", count=min(
                    ceil(i / (sum(self.algorithm_quiz_count.values()) / len(self.algorithm_quiz_count.keys()))) + 1,
                    len(self.algorithm_quiz_count.keys())),
                                                     options=[OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)],
                                                     filtered_resolution=True)
                algorithm_song_rule = HasGroup("Progressive Algorithm Songs", count=i,
                                               options=[OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)],
                                               filtered_resulution=True)
                rule = combined_quiz_unlock & static_quiz_rule & static_song_rule
                self.set_rule(loc, rule)
                if i == ceil(
                        self.combined_quiz_song_count * self.options.combined_quiz_goal / 100) and self.options.combined_quiz_goal > 0:
                    combined_quiz_region.add_event(f"Combined Quiz Goal Reached ({i}/{self.combined_quiz_song_count})",
                                                   f"Victory - Combined Quiz", rule, AMQLocation, items.AMQFixedItem)
                    victory_items.append(f"Victory - Combined Quiz")
                combined_quiz_region.locations.append(loc)
        self.set_completion_rule(HasAll(victory_items))
    
    def get_trap_count(self) -> int:
        multiplier = self.options.traps_percentage.value / 100.0
        trap_count = sum(self.static_quiz_count.values()) + self.combined_quiz_song_count - 1 + self.song_sanity_count
        if self.options.combined_quiz_unlock > 0:
            trap_count -= len(self.static_quiz_count.keys())
        return max(0, floor(trap_count * multiplier))


    ## Sending quiz_song_list for use with AMQ-side per-quiz songList population
    # TODO: check if song sanity count is needed to be sent to AMQ
    def fill_slot_data(self) -> dict:
        return {
            "player_name": self.multiworld.get_player_name(self.player),
            "player_id": self.player,
            "race": self.multiworld.is_race,
            "static_quiz_counts": self.static_quiz_count,
            "static_quiz_song_list": self.quiz_song_ids,
            "algorithm_quiz_counts": self.algorithm_quiz_count,
            "adjusted_combined_quiz_song_count": self.combined_quiz_song_count,
        } | {k: v.value for k, v in asdict(self.options).items()}
