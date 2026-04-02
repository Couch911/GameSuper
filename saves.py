import json
import os

SAVE_FILE = "agro_saves.json"

def _load_all():
    if not os.path.exists(SAVE_FILE):
        return {}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def get_save_info():
    saves = _load_all()
    info = []
    for i in range(1, 4):
        slot_str = str(i)
        if slot_str in saves:
            info.append({"slot": i, "exists": True, "name": saves[slot_str].get("save_name", f"Збереження {i}")})
        else:
            info.append({"slot": i, "exists": False, "name": "Порожньо"})
    return info

def load_game(slot):
    saves = _load_all()
    return saves.get(str(slot), None)

def save_game(slot, name, data):
    saves = _load_all()
    data["save_name"] = name
    saves[str(slot)] = data
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(saves, f, indent=4, ensure_ascii=False)

def delete_save(slot):
    saves = _load_all()
    if str(slot) in saves:
        del saves[str(slot)]
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(saves, f, indent=4, ensure_ascii=False)