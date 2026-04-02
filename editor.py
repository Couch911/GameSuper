# ==========================================
# editor.py - ВІЗУАЛЬНИЙ РЕДАКТОР БАЗИ ТА СЕЙВІВ
# ==========================================
import dearpygui.dearpygui as dpg
import pprint
import os
import ast
import json

# 1. Завантажуємо поточну базу даних
try:
    from data import CROPS_DB, BOSS_DB, POTIONS_DB, EQUIP_DB, GLOBAL_UPGRADES, GAME_CONFIG
except ImportError:
    print("Помилка: Не знайдено файл data.py або в ньому немає GAME_CONFIG!")
    exit()

# 2. Завантажуємо файли збережень (якщо є)
try:
    if os.path.exists("agro_saves.json"):
        with open("agro_saves.json", "r", encoding="utf-8") as f:
            saves_data = json.load(f)
    else:
        saves_data = {}
except Exception as e:
    print(f"Помилка читання сейвів: {e}")
    saves_data = {}

# Визначаємо тип збережень (list або dict), щоб уникнути помилок AttributeError
saves_type = "dict" if isinstance(saves_data, dict) else "list"

# Структура для навігації
DATABASES = {
    "CROPS_DB": {"data": CROPS_DB, "type": "dict", "name": "🌱 Рослини"},
    "BOSS_DB": {"data": BOSS_DB, "type": "dict", "name": "⚔️ Боси"},
    "POTIONS_DB": {"data": POTIONS_DB, "type": "list", "name": "🧪 Зілля"},
    "EQUIP_DB": {"data": EQUIP_DB, "type": "list", "name": "🛡️ Екіпіровка"},
    "GLOBAL_UPGRADES": {"data": GLOBAL_UPGRADES, "type": "list", "name": "🌐 Глобал. Апгрейди"},
    "GAME_CONFIG": {"data": {"Налаштування Балансу": GAME_CONFIG}, "type": "dict", "name": "⚙️ Баланс (Формули)"},
    "SAVES": {"data": saves_data, "type": saves_type, "name": "💾 Файли Збережень"}
}

current_db_key = "CROPS_DB"
current_item_key = list(CROPS_DB.keys())[0]


def save_to_file():
    """Генерує новий код для data.py та зберігає agro_saves.json"""
    try:
        # Збереження data.py
        with open("data.py", "w", encoding="utf-8") as f:
            f.write("# ==========================================\n")
            f.write("# data.py - БАЗА ДАНИХ, ЕКОНОМІКА, КОНТЕНТ\n")
            f.write("# ==========================================\n\n")

            pp = pprint.PrettyPrinter(indent=4, width=150, sort_dicts=False)

            f.write("CROPS_DB = " + pp.pformat(CROPS_DB) + "\n\n")
            f.write("BOSS_DB = " + pp.pformat(BOSS_DB) + "\n\n")
            f.write("POTIONS_DB = " + pp.pformat(POTIONS_DB) + "\n\n")
            f.write("EQUIP_DB = " + pp.pformat(EQUIP_DB) + "\n\n")
            f.write("GLOBAL_UPGRADES = " + pp.pformat(GLOBAL_UPGRADES) + "\n\n")
            f.write("# НОВИЙ СЛОВНИК ДЛЯ РЕДАКТОРА (Всі коефіцієнти гри тут!)\n")
            f.write("GAME_CONFIG = " + pp.pformat(DATABASES["GAME_CONFIG"]["data"]["Налаштування Балансу"]) + "\n")

        # Збереження сейвів
        with open("agro_saves.json", "w", encoding="utf-8") as f:
            json.dump(DATABASES["SAVES"]["data"], f, ensure_ascii=False, indent=4)

        dpg.set_value("status_text", "УСПІШНО ЗБЕРЕЖЕНО! (База data.py та Сейви)")
        dpg.configure_item("status_text", color=(46, 204, 113))
    except Exception as e:
        dpg.set_value("status_text", f"ПОМИЛКА ЗБЕРЕЖЕННЯ: {e}")
        dpg.configure_item("status_text", color=(231, 76, 60))


def select_db(sender, app_data, user_data):
    global current_db_key, current_item_key
    current_db_key = user_data
    db_info = DATABASES[current_db_key]

    if db_info["type"] == "dict":
        current_item_key = list(db_info["data"].keys())[0] if db_info["data"] else None
    else:
        current_item_key = 0 if db_info["data"] else None

    build_item_list()
    build_form()


def select_item(sender, app_data, user_data):
    global current_item_key
    current_item_key = user_data
    build_item_list()
    build_form()


def on_field_change(sender, app_data, user_data):
    key, val_type, obj_ref = user_data
    try:
        if val_type == bool:
            obj_ref[key] = bool(app_data)
        elif val_type == int:
            obj_ref[key] = int(app_data)
        elif val_type == float:
            obj_ref[key] = float(app_data)
        elif val_type == str:
            obj_ref[key] = str(app_data)
        elif val_type == dict or val_type == list:
            obj_ref[key] = ast.literal_eval(app_data)
        elif val_type is type(None):
            if app_data in ["None", "", "none", "null"]:
                obj_ref[key] = None
            else:
                obj_ref[key] = str(app_data)

        dpg.set_value("status_text", "Є незбережені зміни...")
        dpg.configure_item("status_text", color=(241, 196, 15))
    except Exception:
        pass


def build_item_list():
    dpg.delete_item("item_list_group", children_only=True)
    db_info = DATABASES[current_db_key]
    data = db_info["data"]

    with dpg.group(parent="item_list_group"):
        if not data:
            dpg.add_text("Немає даних (Або сейви порожні)", color=(150, 150, 150))
            return

        if db_info["type"] == "dict":
            for k, v in data.items():
                if current_db_key == "SAVES" and isinstance(v, dict):
                    name = f"Слот {k}: {v.get('name', 'Без імені')}"
                else:
                    name = v.get("name", k) if isinstance(v, dict) else k
                btn = dpg.add_button(label=f"{name} [{k}]", width=-1, height=35, user_data=k, callback=select_item)
                if k == current_item_key: dpg.bind_item_theme(btn, theme_active)
        else:  # list
            for idx, v in enumerate(data):
                if current_db_key == "SAVES" and isinstance(v, dict):
                    name = f"Слот {v.get('slot', idx)}: {v.get('name', 'Без імені')}"
                else:
                    name = v.get("name", f"Item {idx}") if isinstance(v, dict) else f"Item {idx}"

                btn = dpg.add_button(label=f"{name} [{idx}]", width=-1, height=35, user_data=idx, callback=select_item)
                if idx == current_item_key: dpg.bind_item_theme(btn, theme_active)


def build_form():
    dpg.delete_item("form_group", children_only=True)
    if current_item_key is None: return

    db_info = DATABASES[current_db_key]

    try:
        item_data = db_info["data"][current_item_key]
    except (KeyError, IndexError):
        return

    with dpg.group(parent="form_group"):
        header_text = item_data.get('name', f"Слот {current_item_key}") if isinstance(item_data,
                                                                                      dict) else current_item_key
        dpg.add_text(f"Редагування: {header_text}", color=(52, 152, 219))
        dpg.add_separator()
        dpg.add_spacer(height=10)

        with dpg.table(header_row=False, borders_innerH=True, borders_innerV=True, resizable=True,
                       policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column(init_width_or_weight=0.25)
            dpg.add_table_column(init_width_or_weight=0.75)

            if isinstance(item_data, dict):
                for k, v in item_data.items():
                    with dpg.table_row():
                        dpg.add_text(f"{k}:", color=(150, 150, 150))
                        val_type = type(v)
                        user_data = (k, val_type, item_data)

                        if isinstance(v, bool):
                            dpg.add_checkbox(default_value=v, user_data=user_data, callback=on_field_change)
                        elif isinstance(v, int):
                            dpg.add_input_int(default_value=v, width=-1, step=1, user_data=user_data,
                                              callback=on_field_change)
                        elif isinstance(v, float):
                            dpg.add_input_float(default_value=v, width=-1, step=0.01, user_data=user_data,
                                                callback=on_field_change)
                        elif isinstance(v, str):
                            dpg.add_input_text(default_value=v, width=-1, user_data=user_data, callback=on_field_change)
                        elif v is None:
                            dpg.add_input_text(default_value="None", width=-1, user_data=user_data,
                                               callback=on_field_change)
                        elif isinstance(v, (dict, list)):
                            dpg.add_input_text(default_value=str(v), width=-1, user_data=user_data,
                                               callback=on_field_change)


# --- ІНІЦІАЛІЗАЦІЯ DPG ---
dpg.create_context()

with dpg.font_registry():
    font_path = "C:/Windows/Fonts/arialbd.ttf"
    if not os.path.exists(font_path): font_path = "C:/Windows/Fonts/arial.ttf"
    try:
        with dpg.font(font_path, 15) as default_font:
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Cyrillic)
        with dpg.font(font_path, 20) as large_font:
            dpg.add_font_range_hint(dpg.mvFontRangeHint_Cyrillic)
        dpg.bind_font(default_font)
    except:
        pass

with dpg.theme() as global_theme:
    with dpg.theme_component(dpg.mvAll):
        dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (20, 20, 25))
        dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (30, 30, 35))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (20, 20, 25))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (30, 30, 35))
        dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 4)
        dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 6)
dpg.bind_theme(global_theme)

with dpg.theme() as theme_active:
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (52, 152, 219))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (41, 128, 185))

with dpg.theme() as theme_save:
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (46, 204, 113))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (39, 174, 96))

# --- СТВОРЕННЯ ВІКНА ---
with dpg.window(tag="Main", label="Editor"):
    with dpg.child_window(height=60, border=False):
        with dpg.group(horizontal=True):
            btn_s = dpg.add_button(label="💾 ЗБЕРЕГТИ ЗМІНИ (База та Сейви)", width=400, height=45,
                                   callback=save_to_file)
            dpg.bind_item_theme(btn_s, theme_save)
            dpg.bind_item_font(btn_s, large_font)
            dpg.add_spacer(width=20)
            dpg.add_text("Всі зміни зберігаються миттєво.", tag="status_text", color=(150, 150, 150))

    with dpg.table(header_row=False, resizable=True, borders_innerV=True, policy=dpg.mvTable_SizingStretchProp):
        dpg.add_table_column(init_width_or_weight=0.2)  # Бази
        dpg.add_table_column(init_width_or_weight=0.25)  # Елементи
        dpg.add_table_column(init_width_or_weight=0.55)  # Форма

        with dpg.table_row():
            with dpg.child_window(border=True, height=-1):
                dpg.add_text("КАТЕГОРІЇ", color=(241, 196, 15))
                dpg.add_separator()
                dpg.add_spacer(height=10)
                for db_key, db_info in DATABASES.items():
                    dpg.add_button(label=db_info["name"], width=-1, height=40, user_data=db_key, callback=select_db)

            with dpg.child_window(border=True, height=-1):
                dpg.add_text("ЕЛЕМЕНТИ", color=(241, 196, 15))
                dpg.add_separator()
                dpg.add_spacer(height=10)
                with dpg.group(tag="item_list_group"): pass

            with dpg.child_window(border=True, height=-1):
                dpg.add_text("НАЛАШТУВАННЯ (Обережно з дужками у списках!)", color=(241, 196, 15))
                dpg.add_separator()
                dpg.add_spacer(height=10)
                with dpg.group(tag="form_group"): pass

dpg.create_viewport(title='AGRO-RPG: Студія Розробника (Ultimate Editor)', width=1200, height=700)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("Main", True)

build_item_list()
build_form()

dpg.start_dearpygui()
dpg.destroy_context()