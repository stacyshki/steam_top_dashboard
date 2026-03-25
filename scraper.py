import requests
import pandas
import numpy
import time
from tqdm import tqdm
from typing import Iterable

COLUMNS_TO_DROP = ['name', 'developer', 'publisher', 'score_rank',
                    'userscore', 'owners', 'positive', 'negative', 'price',
                    'initialprice', 'discount', 'ccu'
]
KEY_TO_DROP_GAME_INFO = ['average_forever', 'average_2weeks','median_forever',
                        'median_2weeks', 'score_rank', 'userscore', 'owners',
                        'languages', 'tags', 'genre', 'developer', 'publisher'
]
ID = []
TOPS = {'forever': ['average_forever', 2], 'in2weeks': ['average_2weeks', 1]}
GAMES_LIST = []
TAGS = {}
LANGUAGES = {}
GENRE = {}
DEVELOPERS = {}
PUBLISHERS = {}

def get_top_games(top: str, by: str, t: int):
    try:
        games = requests.get(
            f'https://steamspy.com/api.php?request=top100{top}'
        ).json()
    except Exception:
        print('An error occurred while requesting the website')
    
    games_df = pandas.json_normalize(games.values())
    
    games_df.drop(columns=COLUMNS_TO_DROP, inplace=True)
    games_df['parse_dt_id'] = numpy.zeros_like(games_df.appid)
    games_df['start_dt_id'] = numpy.zeros_like(games_df.appid) + t
    games_df.sort_values(by, ascending=False, inplace=True)
    games_df['place'] = numpy.arange(1, games_df.shape[0] + 1)
    
    games_df.to_csv(f'top100{top}.csv', index=False)
    ID.extend(games_df.appid.to_list())


def get_game(id: str):
    try:
        game = requests.get(
            f'https://steamspy.com/api.php?request=appdetails&appid={id}'
        ).json()
    except Exception:
        print('An error occurred while requesting the website')
    
    lower_owners = int(''.join(
            game['owners'].split(' .. ')[0].split(',')
        )
    )
    upper_owners = int(''.join(
            game['owners'].split(' .. ')[1].split(',')
        )
    )
    game['owners_min'] = lower_owners
    game['owners_max'] = upper_owners
    
    extract_multiple(game['languages'].split(', '), LANGUAGES, game['appid'])
    extract_multiple(game['genre'].split(', '), GENRE, game['appid'])
    extract_multiple(game['tags'].keys(), TAGS, game['appid'])
    extract_multiple(close_duplicates(game['publisher'].split(', ')),
                    PUBLISHERS, game['appid']
    )
    extract_multiple(close_duplicates(game['developer'].split(', ')),
                    DEVELOPERS, game['appid']
    )
    
    for k in KEY_TO_DROP_GAME_INFO:
        del game[k]
    
    return game


def close_duplicates(from_iter: Iterable[str]):
    cleaned_list = []
    
    for value in from_iter:
        last_val = value.split(' ')[-1]
        
        if last_val.startswith('(') and last_val.endswith(')'):
            value = ' '.join(value.split(' ')[:-1])
        
        if value in cleaned_list:
            continue
        
        cleaned_list.append(value)
    
    return cleaned_list


def extract_multiple(extracting: Iterable, to_dict: dict, dict_value):
    for key in extracting:
            if key in to_dict.keys():
                to_dict[key].append(dict_value)
            else:
                to_dict[key] = [dict_value]


for top, args in tqdm(TOPS.items(), 'Getting top games'):
    get_top_games(top, *args)
    time.sleep(1)

ID = set(ID)

for i in tqdm(ID, 'Getting game info'):
    game = get_game(i)
    
    if game in GAMES_LIST:
        continue
    
    GAMES_LIST.append(game)
    time.sleep(0.5)

game_info_df = pandas.DataFrame(GAMES_LIST)
game_info_df.to_csv('game_info.csv', index=False)

for l, n in zip([TAGS, LANGUAGES, GENRE, PUBLISHERS, DEVELOPERS],
                    ['tag', 'language', 'genre', 'publisher', 'developer']):
    
    pandas.DataFrame(
        [(k, v) for k, values in l.items() for v in values],
        columns=[n, 'appid']
    ).to_csv(f'{n}s.csv', index=False)