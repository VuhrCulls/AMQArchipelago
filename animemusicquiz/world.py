#from collections.abc import Mapping
from typing import Any, List, Dict

from dataclasses import asdict
from collections import namedtuple

from BaseClasses import ItemClassification, Region, Item
from worlds.AutoWorld import World

from . import items, locations, AMQSongLibrary
from . import options as amq_options
from .options import ProgressiveQuizzes, ProgressiveSongs
from .locations import AMQLocation
from .items import AMQFixedItem, AMQSongItem

from math import floor, ceil
from rule_builder.rules import Has, HasGroup, True_, HasGroupUnique, HasFromList
from rule_builder.options import OptionFilter

# TODO: starting block for genre and tag algorithm block quizzes
## -> list of genre and tag ids
## -> quiz clear location not working, add_event

class AMQWorld(World):
    game = "Anime Music Quiz"
    options_dataclass = amq_options.AMQOptions
    options: amq_options.AMQOptions

    item_name_to_id = items.ITEM_NAME_TO_ID
    location_name_to_id = locations.LOCATION_NAME_TO_ID

    option_list = {}  ## Quiz Option IDs
    option_count = {} ## Quiz Option Count

    item_name_groups = {
        "Progressive Songs": {name for name in items.progressive_song_items.keys()},
        "Progressive Quiz": {name for name in items.quiz_items.keys()},
        "Filler Items": {name for name in items.filler_items.keys()},
        "Useful Items": {name for name in items.useful_items.keys()},
        "Traps": {name for name in items.trap_items.keys()},
    }

    song_items = {} ## FULL DATA, needed to send songIDs to AMQ

    ## working variables
    starting_songs = {}
    starting_quizzes = []
    included_songs = {}
    location_count: int

    ## variables sent to AMQ
    final_quiz_song_count: int
    song_sanity_count: int
    randomized_option_list = []  ## Included quizzes + Randomized quizzes
    quiz_song_ids = [[] for i in range(20)] # TODO: LOL MESSY CODE max quiz count is 20 I guess...
    quiz_count = {}

    def generate_early(self):
        option_import = list(self.options.include_quiz_types)
        random_option_types = list(self.options.random_quiz_types)
        anime_categories = list(self.options.anime_categories)
        song_types = list(self.options.song_types)
        song_categories = list(self.options.song_categories)
        quiz_count = self.options.quiz_number.value
        starting_song_count = self.options.starting_song_count.value
        min_song_count = self.options.quiz_song_min.value
        max_song_count = self.options.quiz_song_max.value
        final_quiz_song_count = self.options.final_quiz_song_count.value

        ## Fix yaml errors
        if not random_option_types:
            random_option_types = ["Artist","Composer","Random"]
        if not song_types:
            song_types = ["OP","ED","IN"]
        if not anime_categories:
            anime_categories = ["TV","OVA","ONA","Special","Movie"]
        if not song_categories:
            song_categories = ["Standard","Chanting","Character","Instrumental","Unknown"]
        
        ## Fix egerod's anime categories
        if "TV" in anime_categories:
            anime_categories.append("Season")
        if "Special" in anime_categories:
            anime_categories.append("TV Special")
            
        ## Generate song list based on option restrictions
        self.song_items, self.option_list, self.option_count = AMQSongLibrary.generate_restricted_songlist(
            self.options.year_min,self.options.year_max,song_types, song_categories, anime_categories, self.options.rebroadcasts, self.options.dubs)
        
        ## Option Randomizer if less quiz_types than quiz_number
        if len(option_import) < quiz_count:
            while len(option_import) < quiz_count:
                new_quiz = []
                new_quiz_type = self.random.choice(random_option_types)
                for k,v in self.option_count.items():
                    if new_quiz_type in k and v >= min_song_count and new_quiz not in option_import:
                        new_quiz.append(k)
                option_import.append(self.random.choice(new_quiz))
                continue

        ## Randomize included quizzes if over the given quiz number option
        quiz_list = []
        self.random.shuffle(option_import)
        quiz_list = option_import[:int(quiz_count)]
        self.randomized_option_list = sorted(quiz_list, key=str.lower)
        # print(self.randomized_option_list)

        ## Generate song pool of all quiz songs
        quiz_songs = [[] for i in range(len(self.randomized_option_list))]
        for index, quiz in enumerate(self.randomized_option_list):
            # print(f"Generating songs for quiz {index}: {quiz}")
            option_selected = self.option_list[quiz]
            self.quiz_count.update({quiz: 0})
            self.included_songs.update({quiz: 0})
            if self.options.progressive_songs:
                self.starting_songs.update({quiz: 0})
            quiz_song_type = None
            quiz_year = None
            if "Random: " in quiz:
                if floor(option_selected/10) == 0:
                    match option_selected:
                        case 1:
                            quiz_song_type = ["OP"]
                        case 2:
                            quiz_song_type = ["ED"]
                        case 3:
                            quiz_song_type = ["IN"]
                        case 4:
                            quiz_song_type = ["OP","ED"]
                        case 5:
                            quiz_song_type = ["OP","IN"]
                        case 6:
                            quiz_song_type = ["ED","IN"]
                elif floor(option_selected/10000) == 0:
                    quiz_year = option_selected
                elif floor(option_selected/10000) > 0:
                    match floor(option_selected/10000):
                        case 1:
                            quiz_song_type = ["OP"]
                        case 2:
                            quiz_song_type = ["ED"]
                        case 3:
                            quiz_song_type = ["IN"]
                        case 4:
                            quiz_song_type = ["OP","ED"]
                        case 5:
                            quiz_song_type = ["OP","IN"]
                        case 6:
                            quiz_song_type = ["ED","IN"]
                    quiz_year = option_selected - floor(option_selected/10000) * 10000
            # TODO: there's gotta be a better way to code this
            for song_key, songData in self.song_items.items():
                if option_selected == 6942067:
                    quiz_songs[index].append((songData.song_id, quiz))
                elif ((("Artist: " in quiz and songData.artist_id == option_selected)
                    or ("Composer: " in quiz and songData.composer_id == option_selected))
                    and (songData.song_id, quiz) not in quiz_songs[index]):
                        quiz_songs[index].append((songData.song_id, quiz))
                elif (((quiz_song_type and not quiz_year and songData.song_type in quiz_song_type)
                    or (quiz_year and not quiz_song_type and songData.year == option_selected)
                    or ((quiz_song_type and songData.song_type in quiz_song_type) and (quiz_year and songData.year == quiz_year)))
                    and "Random: " in quiz
                    and (songData.song_id, quiz) not in quiz_songs[index]):
                        quiz_songs[index].append((songData.song_id, quiz))

        ## Randomize songs within each quiz song list
        for song_list in quiz_songs:
            self.random.shuffle(song_list)
            
        ## Fill starting songs from all quiz song pools
        if self.options.progressive_songs:
            i = 0
            while i < starting_song_count:
                random_index = self.random.randrange(0, len(self.randomized_option_list))
                if self.quiz_count[quiz_songs[random_index][0][1]] < max_song_count and len(quiz_songs[random_index]) > 0:
                    random_song = quiz_songs[random_index].pop()
                    self.quiz_song_ids[random_index].append(random_song[0])
                    self.starting_songs[random_song[1]] += 1
                    self.quiz_count[random_song[1]] += 1
                    i += 1

        ## Fill included songs one quiz at a time
        for index, quiz in enumerate(self.randomized_option_list):
            if self.quiz_count[quiz] < max_song_count:
                for _ in range(self.quiz_count[quiz], max_song_count):
                    if len(quiz_songs[index]) <= 0:
                        break
                    self.quiz_song_ids[index].append(quiz_songs[index].pop()[0])
                    self.included_songs[quiz] += 1
                    self.quiz_count[quiz] += 1

        ## Updating option values to send to AMQ
        # print(self.quiz_count)
        quiz_song_sum = sum(self.quiz_count.values())
        if final_quiz_song_count > quiz_song_sum:
            self.final_quiz_song_count = quiz_song_sum
        else:
            self.final_quiz_song_count = final_quiz_song_count
        if self.options.song_sanity_count.value > quiz_song_sum:
            self.song_sanity_count = quiz_song_sum
        else:
            self.song_sanity_count = self.options.song_sanity_count.value

        ## Minus one for final quiz to make room for victory item
        self.location_count = quiz_song_sum + self.final_quiz_song_count - 1 + self.song_sanity_count

        ## Prioritize creation of starting songs
        if self.options.progressive_songs:
            for index, count in enumerate(self.starting_songs.values(), 1):
                for _ in range(0, count):
                    self.multiworld.push_precollected(self.create_item(f"Progressive Song Unlock (Quiz {index})"))
                    if self.options.progressive_quizzes and (index) not in self.starting_quizzes:
                        self.multiworld.push_precollected(self.create_item(f"Quiz {index} Unlock"))
                        self.starting_quizzes.append(index)
                        
        elif self.options.progressive_quizzes:
            i = self.random.randrange(0, len(self.quiz_count.keys()) + 1)
            self.multiworld.push_precollected(self.create_item(f"Quiz {i} Unlock"))
            self.starting_quizzes.append(i)

    def create_item(self, name:str) -> Item:

        if name in items.filler_items:
            return AMQFixedItem(name, ItemClassification.filler, items.filler_items[name], self.player)
        elif name in items.useful_items:
            return AMQFixedItem(name, ItemClassification.useful, items.useful_items[name], self.player)
        elif name in items.trap_items:
            return AMQFixedItem(name, ItemClassification.trap, items.trap_items[name], self.player)
        elif name in items.quiz_items:
            return AMQSongItem(name, self.player, items.quiz_items[name])
        else:
            return AMQSongItem(name, self.player, items.progressive_song_items[name])

    def create_items(self) -> None:
        item_count = 0
        progressive_items = []
        
        for index, count in enumerate(self.included_songs.values(), 1):
            ## Create Progressive Quiz Items
            if self.options.progressive_quizzes:
                if (index) not in self.starting_quizzes:
                    self.multiworld.itempool.append(self.create_item(f"Quiz {index} Unlock"))
                    progressive_items.append(f"Quiz {index} Unlock")
                    item_count += 1
            ## Create Progressive Song Items
            if self.options.progressive_songs:
                for _ in range(0, count):
                    self.multiworld.itempool.append(self.create_item(f"Progressive Song Unlock (Quiz {index})"))
                    progressive_items.append(f"Progressive Song Unlock (Quiz {index})")
                    item_count += 1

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
        if (progressive_items):
            filler_count = floor(0.75 * items_left)
            items_left -= filler_count
            for _ in range(0, filler_count):
                index = self.random.randrange(0, len(filler_list))
                self.multiworld.itempool.append(self.create_item(filler_list[index]))

            ## Create a random assortment of extra progressive items
            for i in range(0, items_left):
                random_item = self.random.choice(progressive_items)
                item = self.create_item(random_item)    
                item.classification = ItemClassification.useful
                self.multiworld.itempool.append(item)
        else:
            for _ in range(0, items_left):
                index = self.random.randrange(0, len(filler_list))
                self.multiworld.itempool.append(self.create_item(filler_list[index]))

    def create_regions(self) -> None:
        ## Menu + Final Quiz Area
        menu_region = Region("Menu", self.player, self.multiworld)
        final_quiz_region = Region("Final Quiz", self.player, self.multiworld)
        self.multiworld.regions += [menu_region, final_quiz_region]
        menu_region.connect(final_quiz_region, "Menu to Final Quiz")

        # TODO: currently unused, would like one region per quiz type
        ## Individual Quiz Regions
        OFFSET = {}
        for index, region_name in enumerate(self.randomized_option_list, 1):
            OFFSET.update({region_name: 0})
            quiz_region = Region(f"{region_name}", self.player, self.multiworld)
            self.multiworld.regions += [quiz_region]
            menu_region.connect(quiz_region, f"Menu to {quiz_region}")
            region_rule = Has(f"Quiz {index} Unlock", options = [OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)], filtered_resolution=True) & Has(f"Progressive Song Unlock (Quiz {index})", count=1, options = [OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)], filtered_resolution=True)
            self.set_rule(self.get_entrance(f"Menu to {quiz_region}"), region_rule)
            OFFSET[region_name] = 20000000 + ((index) * 100000)
        OFFSET.update({"Victory": 90000000})

        ## Unique Correct Songs (Sanity)
        for i in range(1, self.song_sanity_count + 1):
            name = f"{i} Unique Songs Correct"
            loc = AMQLocation(self.player, name, self.location_name_to_id[name], menu_region)
            ## progressive quiz count + 1 for logic leniency, hopefully no brick seeds
            quiz_rule = HasGroup("Progressive Quiz", count = min(ceil(i / (sum(self.quiz_count.values()) / len(self.randomized_option_list))) + 1, len(self.randomized_option_list)), options = [OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)], filtered_resolution=True)
            song_rule = HasGroup("Progressive Songs", count = i, options = [OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)], filtered_resolution=True)
            combined_rule = song_rule & quiz_rule
            self.set_rule(loc, combined_rule)
            menu_region.locations.append(loc)

        # TODO: one region per quiz
        clear_items = []
        for index, quiz in enumerate(self.randomized_option_list, 1):
            for i in range(1, self.quiz_count[quiz]+1):
                ## Per-Quiz High Score Locations
                quiz_region = self.get_region(quiz)
                song_rule = Has(f"Quiz {index} Unlock", options = [OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)], filtered_resolution=True) & Has(f"Progressive Song Unlock (Quiz {index})", count=i, options = [OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)], filtered_resolution=True)
                loc2 = AMQLocation(self.player, f"Quiz {index} High Score - {i}", OFFSET[quiz] + i, quiz_region)
                self.set_rule(loc2, song_rule)
                quiz_region.locations.append(loc2)
                if self.options.final_quiz_unlock > 0 and i == ceil(self.quiz_count[quiz] * self.options.quiz_goal / 100):
                    quiz_region.add_event(f"Quiz {index} Goal Reached ({i}/{self.quiz_count[quiz]})", f"Quiz {index} Clear", song_rule, AMQLocation, items.AMQFixedItem)
                    clear_items.append(f"Quiz {index} Clear")
        
        ## Final Quiz Location Creation
        if self.options.final_quiz_unlock > 0:
            clear_items_count = ceil(self.options.final_quiz_unlock * len(clear_items) / 100)
            FINAL_QUIZ_UNLOCK = HasFromList(*tuple(clear_items), count = clear_items_count)
        else:
            FINAL_QUIZ_UNLOCK = True_()
        menu_to_final = self.get_entrance("Menu to Final Quiz")
        self.set_rule(menu_to_final, FINAL_QUIZ_UNLOCK)
        OFFSET.update({"Final Quiz": 60000000})
        for i in range (1, self.final_quiz_song_count+1):
            loc = AMQLocation(self.player, f"Final Quiz High Score - {i}", OFFSET["Final Quiz"] + i, final_quiz_region)
            quiz_rule = HasGroupUnique("Progressive Quiz", count = min(ceil(i / (sum(self.quiz_count.values()) / len(self.randomized_option_list))) + 1, len(self.randomized_option_list)), options=[OptionFilter(ProgressiveQuizzes, ProgressiveQuizzes.option_true)], filtered_resolution=True)
            song_rule = HasGroup("Progressive Songs", count=i, options=[OptionFilter(ProgressiveSongs, ProgressiveSongs.option_true)], filtered_resolution=True)
            rule = FINAL_QUIZ_UNLOCK & quiz_rule & song_rule
            self.set_rule(loc, rule)
            if i == ceil(self.final_quiz_song_count * self.options.final_quiz_goal / 100):
                loc.place_locked_item(AMQFixedItem("Victory", ItemClassification.progression, OFFSET["Victory"], self.player))
            final_quiz_region.locations.append(loc)
        self.set_completion_rule(Has("Victory"))

    def get_trap_count(self) -> int:
        multiplier = self.options.traps_percentage.value / 100.0
        trap_count = sum(self.quiz_count.values()) + self.final_quiz_song_count - 1 + self.song_sanity_count
        if self.options.final_quiz_unlock > 0:
            trap_count -= len(self.quiz_count.keys())
        return max(0, floor(trap_count * multiplier))

    ## Sending quiz_song_list for use with AMQ-side per-quiz songList population
    # TODO: check if song sanity count is needed to be sent to AMQ
    def fill_slot_data(self) -> dict:
        return {
            "player_name": self.multiworld.get_player_name(self.player),
            "player_id": self.player,
            "race": self.multiworld.is_race,
            "quiz_counts": self.quiz_count,
            "quiz_song_list": self.quiz_song_ids,
            "adjusted_final_quiz_song_count": self.final_quiz_song_count,
            "adjusted_song_sanity_count": self.song_sanity_count,
        } | {k: v.value for k, v in asdict(self.options).items()}
