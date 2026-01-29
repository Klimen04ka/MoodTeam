import os
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

class Config:
    MAIN_SERVER_ID = 1385630372515025057
    TOKEN = os.getenv('DISCORD_TOKEN', '')  # Безопасная загрузка токена из .env
    
    # Вебхук для логирования работы бота (необязательно)
    WEBHOOK_URL = os.getenv('WEBHOOK_URL', '')  # Загрузка из .env

    THREADS = {
        "words":    1463888413043327099,
        "caps":     1463888489887170787,
        "joins":    1463888560930295960,
        "roles":    1463888620392812555,
        "links":    1463888685723549707,
        "voice":    1463888754727981087,
        "avatars":  1463888813406289961,
        "nicks":    1463888875305828444,
        "messages": 1463888291295133845,
        "channels": 1463888116661223466  
    }

    EMOJI_JOIN  = "<:speakerfilledaudiotool:1463893822630265035>"
    EMOJI_MOVE  = "<:speakerfilledaudiotool2:1463893880431706161>"
    EMOJI_LEAVE = "<:speakerfilledaudiotool1:1463893854091612332>"

    BAD_WORDS = [
        'сука','блять','бля','ебать','хуй','пизда','пидор','пидорас','даун','долбоеб',
        'мудак','дебил','идиот','говно','срать','ублюдок','сучка','хер','херня','жопа',
        'пиздец','ебаный','нахуй','нахер','блядь','ебанутый','уебок','пидр','лох','гей',
        'ноль','клоун','кухарка','еблан','хохол','москаль','шлюха','долбаёб','глупый',
        'дурак','попуск','бездарь','хуйло','иди нахуй','ебаная русня','глупенький',
        'ебанутые','уебан','животное','тупой','пиздабол','хуесос','mq','бляха','мухаха',
        'пидорок','залупа','мандой','манда','хуила','хуеплет','ебланище','мудозвон',
        'мудила','гондон','чмо','сволочь','овца','быдло','мразь','мразота','урод'
    ]
    
    # Система проверки тегов (включая все возможные обходы)
    TAG_ROLES = {}
    
    # Генерируем все варианты для каждой должности и каждого сервера
    positions = {
        "ГА": [1385708715034017882],  # Главный Администратор
        "ЗГА": [1385708721052582052],  # Зам ГА
        "ГС ГОС": [1385709134099386528],  # Главный следящий ГОС
        "ГС ОПГ": [1385709134099386528],  # Главный следящий ОПГ
        "ЗГС ГОС": [1385709135554936894],  # Зам ГС ГОС
        "ЗГС ОПГ": [1385709135554936894],  # Зам ГС ОПГ
        "A": [1385708985159778354, 1385708992294293594, 1385708994923855963, 1385709005510414346],  # Администратор
        "LD": [1385881851075493908],  # Лидер
        "Зам LD": [1385881882654146611],  # Зам лидера
    }
    
    # Для каждой должности генерируем ВСЕ возможные варианты написания
    for position, role_ids in positions.items():
        # Для серверов 01-21
        for i in range(1, 22):
            server_num = str(i).zfill(2)
            
            # Все возможные варианты написания:
            variations = [
                f"[{position} | {server_num}]",      # [ГА | 01]
                f"[{position}|{server_num}]",        # [ГА|01]
                f"[{position} {server_num}]",        # [ГА 01]
                f"[{position}{server_num}]",         # [ГА01]
                f"[{position.upper()} | {server_num}]",   # [ГА | 01] (верхний регистр)
                f"[{position.upper()}|{server_num}]",     # [ГА|01]
                f"[{position.upper()} {server_num}]",     # [ГА 01]
                f"[{position.upper()}{server_num}]",      # [ГА01]
            ]
            
            # Варианты с латиницей (для обхода)
            latin_map = {
                "А": "A", "В": "B", "С": "C", "Е": "E", "К": "K", 
                "М": "M", "Н": "H", "О": "O", "Р": "P", "Т": "T", "Х": "X"
            }
            
            # Создаём латинский вариант должности
            latin_position = position
            for cyr, lat in latin_map.items():
                latin_position = latin_position.replace(cyr, lat)
            
            if latin_position != position:
                variations.extend([
                    f"[{latin_position} | {server_num}]",   # [GA | 01]
                    f"[{latin_position}|{server_num}]",     # [GA|01]
                    f"[{latin_position} {server_num}]",     # [GA 01]
                    f"[{latin_position}{server_num}]",      # [GA01]
                ])
            
            # Добавляем все варианты в словарь
            for variant in variations:
                TAG_ROLES[variant] = role_ids
        
        # Вариант "Сервер"
        variations_server = [
            f"[{position} | Сервер]",
            f"[{position}|Сервер]",
            f"[{position} Сервер]",
            f"[{position}Сервер]",
        ]
        for variant in variations_server:
            TAG_ROLES[variant] = role_ids
    
    # Discord должности (без номеров серверов)
    discord_positions = {
        "K": [1385729294789120271],
        "DS": [1386670854523588689],
        "GMD": [1386670846768320685],
        "MD": [1386670856352301188]
    }
    
    for position, role_ids in discord_positions.items():
        # Варианты написания
        TAG_ROLES[f"[{position}]"] = role_ids
        TAG_ROLES[f"[{position.lower()}]"] = role_ids
        TAG_ROLES[f"[{position.upper()}]"] = role_ids
        
        # Латинские варианты
        latin_map = {"К": "K", "Д": "D", "С": "C", "М": "M"}
        latin_position = position
        for cyr, lat in latin_map.items():
            latin_position = latin_position.replace(cyr, lat)
        
        if latin_position != position:
            TAG_ROLES[f"[{latin_position}]"] = role_ids
            TAG_ROLES[f"[{latin_position.lower()}]"] = role_ids
            TAG_ROLES[f"[{latin_position.upper()}]"] = role_ids

