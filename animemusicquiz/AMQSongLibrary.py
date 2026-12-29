import json, unicodedata, re, requests
from typing import Dict, NamedTuple
from .models import Anime, SongLink, Song, JAPANESE
from collections import Counter
from .items import algorithm_quiz_name_to_id


class SongData(NamedTuple):
    song_id: int
    artist_id: int
    composer_id: int
    anime_name: str
    year: int
    song_type: str
    song_category: str
    anime_category: str
    quiz: str


song_results = []


def decode_master_list(master_list):
    for master_anime in master_list['animeMap'].values():
        anime = Anime(master_anime)
        for master_song_links in master_anime['songLinks'].values():
            for master_song_link in master_song_links:
                song_link = SongLink(master_song_link)
                song_link.song = Song.from_master_list(master_list, master_song_link['songId'])
                song_link.anime = anime
                yield song_link


def generate_restricted_songlist(year_min, year_max, song_types, song_categories, anime_categories, rb, dub):
    STATIC_QUIZ_LIST: Dict[str, int] = {}
    option_song_count = []

    r = requests.get("https://animemusicquiz.com/libraryMasterList")
    if not r.ok:
        print(f"Failed to request master list from AMQ: {r.status_code}")

    master_list = r.json()
    song_links = [song_link for song_link in decode_master_list(master_list)]

    for song_link in reversed(song_links):
        ## Check for yaml restrictions
        if not song_link.uploaded:
            continue
        if not (year_min <= song_link.anime.year <= year_max):
            continue
        if not rb and song_link.rebroadcast != rb:
            continue
        if not dub and song_link.dub != dub:
            continue
        if song_link.song.category.name() not in song_categories:
            continue
        if song_link.type.name() not in song_types:
            continue
        if song_link.anime.category.name not in anime_categories:
            continue

        ## Artists:
        for artist in song_link.song.artist.all_artists():
            key = f"Artist: {artist.name}"
            STATIC_QUIZ_LIST[key] = artist.id
            option_song_count.append(key)
            add_to_songlist(song_link, artist.id, key)

        ## Composers:
        try:
            for composer in song_link.song.composer.all_artists():
                key = f"Composer: {composer.name}"
                STATIC_QUIZ_LIST[key] = composer.id
                option_song_count.append(key)
                add_to_songlist(song_link, composer.id, key)
        except AttributeError:
            pass

        ## Year:
        key = f"Random: {song_link.anime.year}"
        year = song_link.anime.year
        STATIC_QUIZ_LIST[key] = year
        option_song_count.append(key)
        add_to_songlist(song_link, year, key)

        ## Random Song Types:
        song_type = song_link.type.name()
        if song_type == "OP":
            song_type_dict = {
                "OP": 1,
                "OP/ED": 4,
                "OP/IN": 5,
            }
        if song_type == "ED":
            song_type_dict = {
                "ED": 2,
                "OP/ED": 4,
                "ED/IN": 6,
            }
        if song_type == "IN":
            song_type_dict = {
                "IN": 3,
                "OP/IN": 5,
                "ED/IN": 6,
            }
        for song_type_name, song_type_id in song_type_dict.items():
            key = f"Random: {song_type_name}"

            STATIC_QUIZ_LIST[key] = song_type_id
            option_song_count.append(key)
            add_to_songlist(song_link, song_type_id, key)

        ## Random Year + Song Types:
        for song_type_name, song_type_id in song_type_dict.items():
            key = f"Random: {year} {song_type_name}"
            id = song_type_id * 10000 + year
            STATIC_QUIZ_LIST[key] = id
            option_song_count.append(key)
            add_to_songlist(song_link, id, key)

        ## Full Random:
        STATIC_QUIZ_LIST[f"Random"] = 6942067
        option_song_count.append(f"Random")
        add_to_songlist(song_link, 6942067, f"Random")

    STATIC_QUIZ_COUNT: Dict[str, int] = {option_name: option_count for option_name, option_count in
                                         Counter(sorted(option_song_count)).items()}
    SONG_LIST: Dict[str, SongData] = {
        f"{song_name} ({quiz})": SongData(song_id, artist_id, composer_id, anime_name, year, song_type, song_category,
                                          anime_category, quiz)
        for song_id, song_name, artist_id, composer_id, anime_name, year, song_type, song_category, anime_category, quiz
        in song_results
    }

    return SONG_LIST, STATIC_QUIZ_LIST, STATIC_QUIZ_COUNT


def add_to_songlist(song_link, id, key):
    song_id = song_link.ann_song_id
    song_name = re.sub('[<>]', "",
                       unicodedata.normalize('NFKD', song_link.song.name).encode('ascii', 'ignore').decode('ascii'))

    ## Artist ID
    if "Artist: " in key:
        artist_id = id
    else:
        artist_id = song_link.song.artist.id

    ## Composer ID
    if "Composer: " in key:
        composer_id = id
    else:
        try:
            composer_id = song_link.song.composer.id
        except AttributeError:
            composer_id = None

    ##Anime Name
    anime_name = song_link.anime.names.name(JAPANESE)
    normal_anime_name = re.sub('[<>]', "",
                               unicodedata.normalize('NFKD', anime_name).encode('ascii', 'ignore').decode('ascii'))

    year = song_link.anime.year
    song_category = song_link.song.category.name()
    song_type = song_link.type.name()
    anime_category = song_link.anime.category.name

    item = (song_id, f"{song_name}", artist_id, composer_id, f"{normal_anime_name}", year, song_type, song_category,
            anime_category, f"{key}")
    song_results.append(item)


##STATIC_QUIZ_LIST initial population for options.py
STATIC_QUIZ_LIST: Dict[str, int] = {}
ALGORITHM_QUIZ_LIST: Dict[str, int] = {}

r = requests.get("https://animemusicquiz.com/libraryMasterList")
if not r.ok:
    print(f"Failed to request master list from AMQ: {r.status_code}")

master_list = r.json()
song_links = [song_link for song_link in decode_master_list(master_list)]

for song_link in reversed(song_links):
    ## Check for broken links
    if not song_link.uploaded:
        continue

    ## Artists:
    for artist in song_link.song.artist.all_artists():
        STATIC_QUIZ_LIST[f"Artist: {artist.name}"] = artist.id

    ## Composers:
    try:
        for composer in song_link.song.composer.all_artists():
            STATIC_QUIZ_LIST[f"Composer: {composer.name}"] = composer.id
    except AttributeError:
        pass

    ##year:
    year = song_link.anime.year
    STATIC_QUIZ_LIST[f"Random: {year}"] = year

    ##random song types:
    song_type = song_link.type.name()
    if song_type == "OP":
        song_type_dict = {
            "OP": 1,
            "OP/ED": 4,
            "OP/IN": 5,
        }
    if song_type == "ED":
        song_type_dict = {
            "ED": 2,
            "OP/ED": 4,
            "ED/IN": 6,
        }
    if song_type == "IN":
        song_type_dict = {
            "IN": 3,
            "OP/IN": 5,
            "ED/IN": 6,
        }

    ##random year + song types:
    for song_type_name, song_type_id in song_type_dict.items():
        id = song_type_id * 10000 + year
        STATIC_QUIZ_LIST[f"Random: {year} {song_type_name}"] = id

STATIC_QUIZ_LIST.update({
    "Random": 6942067,
    "Random: OP": 1,
    "Random: ED": 2,
    "Random: IN": 3,
    "Random: OP/ED": 4,
    "Random: OP/IN": 5,
    "Random: ED/IN": 6,
})

for quiz, id in algorithm_quiz_name_to_id.items():
    ALGORITHM_QUIZ_LIST[quiz] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} OP"] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} ED"] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} IN"] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} OP/ED"] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} OP/IN"] = id
    ALGORITHM_QUIZ_LIST[f"{quiz} ED/IN"] = id

with open("option_list.json", 'w', encoding="utf-8") as f:
# json.dump(results, f, ensure_ascii=False)
    for k, v in STATIC_QUIZ_LIST.items():
        f.write(f"{k}: {v},\n")
