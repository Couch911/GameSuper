# ==========================================
# ui.py - ІНТЕРФЕЙС DEARPYGUI (CRASH PROTECTED)
# ==========================================
import dearpygui.dearpygui as dpg
import time
import os
import saves
from data import CROPS_DB, BOSS_DB, POTIONS_DB, EQUIP_DB, GLOBAL_UPGRADES, GAME_CONFIG
import ui_theme
import ui_tabs


def fmt(num): return f"{int(num):,}".replace(",", " ")


KEY_NAMES = {getattr(dpg, k): k.replace("mvKey_", "") for k in dir(dpg) if k.startswith("mvKey_")}
CUSTOM_NAMES = {256: "Space", 257: "Enter", 265: "Tab", 266: "Shift", 258: "Tab", 192: "Тильда (~)", 290: "F1"}
KEY_NAMES.update(CUSTOM_NAMES)


def get_key_name(code):
    if code in KEY_NAMES: return KEY_NAMES[code]
    try:
        char = chr(code).upper()
        if char.isprintable() and not char.isspace(): return char
    except:
        pass
    return f"Кнопка {code}"


ACTION_NAMES = {
    "nav_pump": "Локація: Насосна Станція", "nav_crop_a": "Локація: Грядка A", "nav_crop_b": "Локація: Грядка B",
    "nav_crop_c": "Локація: Грядка C", "nav_crop_d": "Локація: Грядка D", "nav_crop_e": "Локація: Грядка E",
    "nav_crop_f": "Локація: Грядка F",
    "tab_market": "Вкладка: Склад", "tab_farms": "Вкладка: Генератори", "tab_boss": "Вкладка: Боси",
    "tab_craft": "Вкладка: Кузня", "tab_global": "Вкладка: Глобал",
    "act_fert_all": "Дія: Удобрити всі грядки"
}

menu_view = "main"
binding_action = None


def start_ui(engine):
    dpg.create_context()
    T = ui_theme.init_themes()

    # Створюємо спеціальну тему для вибраної локації
    with dpg.theme() as theme_active_nav:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button, (142, 68, 173))  # Яскраво Фіолетовий
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (155, 89, 182))
            dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255))
    T["btn_active_nav"] = theme_active_nav

    # --- 1. КОНСОЛЬ (АНАЛІТИКА) ---
    def log_to_console(msg, color=ui_theme.C_TEXT):
        dpg.add_text(msg, color=color, parent="console_log")
        dpg.set_y_scroll("console_log", dpg.get_y_scroll_max("console_log") + 100)

    def execute_command(sender, app_data, user_data):
        cmd = app_data.strip().lower()
        dpg.set_value("console_input", "")
        if not cmd: return
        log_to_console(f"> {cmd}", ui_theme.C_BLUE)

        if cmd == "help":
            log_to_console(" ТЕХНІЧНІ КОМАНДИ:", ui_theme.C_GOLD)
            log_to_console("  stats      - показати розгорнуті характеристики", ui_theme.C_MUTED)
            log_to_console("  prices     - показати поточні ціни на ринку", ui_theme.C_MUTED)
            log_to_console("  bosses     - здоров'я та урон босів", ui_theme.C_MUTED)
            log_to_console("  status     - стан системи", ui_theme.C_MUTED)
            log_to_console("  saves      - інформація про збереження", ui_theme.C_MUTED)
            log_to_console("  ping       - перевірка рушія", ui_theme.C_MUTED)
            log_to_console("  quit       - екстрений вихід", ui_theme.C_MUTED)
        elif cmd == "status":
            log_to_console(f">> СИСТЕМА ОК. Локація: {engine.curr_loc}", ui_theme.C_GREEN)
        elif cmd == "saves":
            log_to_console(f"Розташування: {os.path.abspath('agro_saves.json')}", ui_theme.C_TEXT)
        elif cmd == "quit":
            dpg.stop_dearpygui()
        elif cmd == "ping":
            log_to_console("Pong! Engine is active.", ui_theme.C_GREEN)
        elif cmd == "stats":
            log_to_console(f"[STATS] Базовий Урон: {engine.stats.get('dmg', 1)}", ui_theme.C_GOLD)
            log_to_console(f"[STATS] Броня: {engine.stats.get('armor', 0)}", ui_theme.C_GOLD)
            log_to_console(f"[STATS] Пасивний дохід: {engine.passive_inc} $/с", ui_theme.C_GOLD)
        elif cmd == "prices":
            log_to_console("ПОТОЧНІ ЦІНИ ПРОДАЖУ:", ui_theme.C_GREEN)
            for cid in CROPS_DB: log_to_console(f" {CROPS_DB[cid]['name']}: {fmt(engine.get_crop_price(cid))} $",
                                                ui_theme.C_MUTED)
        elif cmd == "bosses":
            log_to_console("ІНФОРМАЦІЯ ПРО БОСІВ:", ui_theme.C_RED)
            for bid, b in BOSS_DB.items():
                hp = int(b['hp'] * (1.0 + engine.boss_kills.get(bid, 0) * GAME_CONFIG["boss_hp_growth"]))
                log_to_console(f" {b['name']}: ХП {fmt(hp)}, Урон {fmt(b['dps'])}/с", ui_theme.C_MUTED)
        else:
            log_to_console(f"Команди '{cmd}' не існує.", ui_theme.C_RED)

    def global_key_handler(sender, app_data):
        global binding_action
        if binding_action:
            engine.keys[binding_action] = app_data
            binding_action = None
            engine.save_game();
            build_settings_tab()
            return

        focused = dpg.get_focused_item()
        if focused:
            try:
                item_type = dpg.get_item_info(focused).get("type", "")
                if "Input" in item_type:
                    if app_data not in [dpg.mvKey_Tilde, dpg.mvKey_F1, 192]: return
            except:
                pass

        if app_data in [dpg.mvKey_Tilde, dpg.mvKey_F1, 192]:
            if dpg.is_item_shown("Console Window"):
                dpg.hide_item("Console Window")
            else:
                dpg.show_item("Console Window"); dpg.focus_item("console_input")
            return

        if dpg.is_item_shown("Console Window"): return

        if dpg.is_item_shown("Primary Window"):
            for action, key in engine.keys.items():
                if app_data == key:
                    if action.startswith("nav_"):
                        loc = action.replace("nav_", "")
                        if not engine.active_boss: engine.curr_loc = loc; build_center_panel()
                    elif action.startswith("tab_"):
                        dpg.set_value("main_tab_bar", action)
                    elif action == "act_fert_all":
                        engine.fert_all(); build_center_panel()

    with dpg.handler_registry():
        dpg.add_key_press_handler(callback=global_key_handler)

    # --- 2. ДІЇ UI ---
    def wrap_action(action_func, rebuild_center=False, rebuild_tabs=False):
        def inner(sender, app_data, user_data):
            if user_data is not None:
                if isinstance(user_data, tuple):
                    action_func(*user_data)
                else:
                    action_func(user_data)
            else:
                action_func()
            if rebuild_center: build_center_panel()
            if rebuild_tabs: build_tabs()

        return inner

    def set_location(loc):
        if not engine.active_boss: engine.curr_loc = loc; build_center_panel()

    def set_menu_state(state):
        global menu_view; menu_view = state; build_main_menu()

    def create_new_game_handler():
        name = dpg.get_value("inp_save_name")
        empty_slot = next((s['slot'] for s in saves.get_save_info() if not s['exists']), None)
        if empty_slot is not None:
            engine.new_game(empty_slot, name)
            dpg.hide_item("Menu Window");
            dpg.show_item("Primary Window");
            dpg.set_primary_window("Primary Window", True)
            build_center_panel();
            build_tabs()
        else:
            engine.status_msg = "Слоти збережень зайняті!"

    def load_and_play(sender, app_data, slot):
        engine.load_save(slot)
        dpg.hide_item("Menu Window");
        dpg.show_item("Primary Window");
        dpg.set_primary_window("Primary Window", True)
        build_center_panel();
        build_tabs()

    def save_and_exit():
        engine.save_game();
        engine.save_slot = None
        dpg.hide_item("Primary Window");
        set_menu_state("main");
        dpg.show_item("Menu Window");
        dpg.set_primary_window("Menu Window", True)

    def set_upg_mult(sender, app_data, user_data):
        engine.upg_mult = int(app_data.replace("x", ""));
        build_center_panel()

    def start_binding(sender, app_data, user_data):
        global binding_action;
        binding_action = user_data;
        build_settings_tab()

    def build_settings_tab():
        if dpg.does_item_exist("settings_container"):
            dpg.delete_item("settings_container", children_only=True)
            with dpg.group(parent="settings_container"):
                b_c = dpg.add_button(label="ВІДКРИТИ ПАНЕЛЬ АНАЛІТИКИ (або F1 / Тильду)", width=-1, height=45,
                                     callback=lambda: [dpg.show_item("Console Window"),
                                                       dpg.focus_item("console_input")])
                dpg.bind_item_theme(b_c, T["btn_gray"]);
                dpg.add_spacer(height=15)
                dpg.add_text("Клікніть на кнопку, а потім натисніть потрібну клавішу.", color=ui_theme.C_MUTED);
                dpg.add_spacer(height=10)
                for action, code in engine.keys.items():
                    with dpg.group(horizontal=True):
                        with dpg.group(width=280):
                            dpg.add_text(f"{ACTION_NAMES.get(action, action)}:", color=ui_theme.C_GOLD)
                        if binding_action == action:
                            btn = dpg.add_button(label="Натисніть клавішу...", width=150);
                            dpg.bind_item_theme(btn, T["btn_yellow"])
                        else:
                            btn = dpg.add_button(label=get_key_name(code), width=150, user_data=action,
                                                 callback=start_binding);
                            dpg.bind_item_theme(btn, T["btn_gray"])
                    dpg.add_spacer(height=2)

    def build_main_menu():
        global menu_view
        dpg.delete_item("Menu Window", children_only=True)
        with dpg.group(parent="Menu Window"):
            dpg.add_spacer(height=100)
            with dpg.group(horizontal=True):
                dpg.add_spacer(width=450);
                t = dpg.add_text("AGRO-RPG: IMPERIA", color=ui_theme.C_GOLD)
                if "font_lg" in T: dpg.bind_item_font(t, T["font_lg"])
            dpg.add_spacer(height=50)

            if menu_view == "main":
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b1 = dpg.add_button(label="ПРОДОВЖИТИ ГРУ", width=350, height=60,
                                        callback=lambda: set_menu_state("continue"));
                    dpg.bind_item_theme(b1, T["btn_blue"])
                dpg.add_spacer(height=10)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b2 = dpg.add_button(label="НОВА ГРА", width=350, height=60, callback=lambda: set_menu_state("new"));
                    dpg.bind_item_theme(b2, T["btn_green"])
                dpg.add_spacer(height=10)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b3 = dpg.add_button(label="ВИХІД", width=350, height=60, callback=lambda: dpg.stop_dearpygui());
                    dpg.bind_item_theme(b3, T["btn_gray"])

            elif menu_view == "continue":
                has_saves = False
                for s in saves.get_save_info():
                    if s['exists']:
                        has_saves = True
                        with dpg.group(horizontal=True):
                            dpg.add_spacer(width=300)
                            b1 = dpg.add_button(label=f"Грати: {s['name']} (Слот {s['slot']})", width=450, height=50,
                                                user_data=s['slot'], callback=load_and_play);
                            dpg.bind_item_theme(b1, T["btn_blue"])
                            b2 = dpg.add_button(label="Видалити", width=140, height=50, user_data=s['slot'],
                                                callback=lambda s, a, u: [engine.delete_save(u), build_main_menu()]);
                            dpg.bind_item_theme(b2, T["btn_red"])
                        dpg.add_spacer(height=10)
                if not has_saves:
                    with dpg.group(horizontal=True): dpg.add_spacer(width=450); dpg.add_text("Немає збережених ігор.",
                                                                                             color=ui_theme.C_MUTED)
                dpg.add_spacer(height=20)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b_back = dpg.add_button(label="НАЗАД", width=350, height=50,
                                            callback=lambda: set_menu_state("main"));
                    dpg.bind_item_theme(b_back, T["btn_gray"])

            elif menu_view == "new":
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=400);
                    dpg.add_text("Назва ферми:", color=ui_theme.C_MUTED)
                    dpg.add_input_text(tag="inp_save_name", width=300, default_value="Моя Ферма")
                dpg.add_spacer(height=20)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b_cr = dpg.add_button(label="СТВОРИТИ ГРУ", width=350, height=60, callback=create_new_game_handler);
                    dpg.bind_item_theme(b_cr, T["btn_green"])
                dpg.add_spacer(height=10)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=450);
                    b_back = dpg.add_button(label="НАЗАД", width=350, height=50,
                                            callback=lambda: set_menu_state("main"));
                    dpg.bind_item_theme(b_back, T["btn_gray"])

    def build_center_panel():
        dpg.delete_item("center_panel", children_only=True)
        with dpg.group(parent="center_panel"):
            if engine.active_boss:
                b = BOSS_DB[engine.active_boss]
                kills = engine.boss_kills.get(engine.active_boss, 0)
                hp_actual = int(b['hp'] * (1.0 + kills * GAME_CONFIG["boss_hp_growth"]))
                dpg.add_text("АРЕНА БОЙОВИХ ДІЙ", color=ui_theme.C_RED);
                dpg.add_separator();
                dpg.add_spacer(height=10)
                dpg.add_text(f"Ворог: {b['name']} (Рівень: {kills + 1})", color=ui_theme.C_TEXT)
                pb = dpg.add_progress_bar(tag="boss_hp_bar", width=-1, height=40,
                                          overlay=f"ХП: {fmt(engine.boss_hp)} / {fmt(hp_actual)}")
                dpg.bind_item_theme(pb, T["pb_red"]);
                dpg.add_spacer(height=20)

                if not engine.boss_started:
                    btn = dpg.add_button(label="ПОЧАТИ БІЙ", width=-1, height=70, user_data="start",
                                         callback=wrap_action(lambda x: setattr(engine, 'boss_started', True), True))
                    dpg.bind_item_theme(btn, T["btn_red"])
                else:
                    btn = dpg.add_button(label="АТАКУВАТИ!", tag="btn_boss_attack", width=-1, height=90,
                                         callback=wrap_action(engine.hit_boss, True))
                    dpg.bind_item_theme(btn, T["btn_red"])
                    with dpg.group(horizontal=True):
                        bh = dpg.add_button(label=f"Лікуватись ({engine.inv.get('heal_pot', 0)} шт)", width=200,
                                            height=50, callback=wrap_action(engine.heal_combat, True));
                        dpg.bind_item_theme(bh, T["btn_green"])
                        bf = dpg.add_button(label="Втекти", width=200, height=50,
                                            callback=wrap_action(engine.flee_boss, True));
                        dpg.bind_item_theme(bf, T["btn_gray"])

            elif engine.curr_loc == "pump":
                dpg.add_text("ЦЕНТРАЛЬНИЙ НАСОС", color=ui_theme.C_BLUE);
                dpg.add_separator()

                with dpg.group(horizontal=True):
                    dpg.add_text("Множ:", color=ui_theme.C_GOLD)
                    dpg.add_combo(items=["x1", "x5", "x10", "x20"], default_value=f"x{engine.upg_mult}", width=70,
                                  callback=set_upg_mult)
                    dpg.add_spacer(width=20)
                    b_m_p = dpg.add_button(label="[ MAX UPG НАСОС ]", width=-1,
                                           callback=wrap_action(engine.upg_pump_max, True))
                    dpg.bind_item_theme(b_m_p, T["btn_gold"])
                dpg.add_spacer(height=10)

                b1 = dpg.add_button(label="КАЧАТИ ВОДУ ВРУЧНУ", width=-1, height=60,
                                    callback=wrap_action(engine.manual_pump));
                dpg.bind_item_theme(b1, T["btn_blue"]);
                dpg.add_spacer(height=15)

                dpg.add_text("Покращення станції:", color=ui_theme.C_MUTED)
                with dpg.table(header_row=False, borders_innerV=True, resizable=True):
                    dpg.add_table_column();
                    dpg.add_table_column();
                    dpg.add_table_column()
                    with dpg.table_row():
                        b_man = dpg.add_button(label="Потужність Рук", tag="btn_pump_man", width=-1, height=65,
                                               user_data="man", callback=wrap_action(engine.buy_pump_upg, True))
                        b_aut = dpg.add_button(label="Авто-Насос", tag="btn_pump_auto", width=-1, height=65,
                                               user_data="auto", callback=wrap_action(engine.buy_pump_upg, True))
                        b_max = dpg.add_button(label="Ємність Бака", tag="btn_pump_max", width=-1, height=65,
                                               user_data="max", callback=wrap_action(engine.buy_pump_upg, True))

            else:
                plot = engine.gh[engine.curr_loc]
                dpg.add_text(f"ЛОКАЦІЯ: {plot['name']}", color=ui_theme.C_GREEN)
                dpg.add_separator();
                dpg.add_spacer(height=5)

                with dpg.table(header_row=False, borders_innerV=True, resizable=True,
                               policy=dpg.mvTable_SizingStretchProp):
                    dpg.add_table_column(init_width_or_weight=0.65);
                    dpg.add_table_column(init_width_or_weight=0.35)
                    with dpg.table_row():
                        with dpg.child_window(border=False, height=-1):
                            with dpg.group(horizontal=True):
                                dpg.add_text("[ АКТИВНІ КУЛЬТУРИ ]", color=ui_theme.C_MUTED)
                                dpg.add_spacer(width=20)
                                dpg.add_text("Множ:", color=ui_theme.C_GOLD)
                                dpg.add_combo(items=["x1", "x5", "x10", "x20"], default_value=f"x{engine.upg_mult}",
                                              width=70, callback=set_upg_mult)

                            if plot.get("crops"):
                                b_m_all = dpg.add_button(label="[ MAX UPG ВСІ РОСЛИНИ НА ГРЯДЦІ ]",
                                                         tag="btn_upg_plot_max", width=-1,
                                                         callback=wrap_action(engine.upg_plot_max, True))
                                dpg.bind_item_theme(b_m_all, T["btn_gold"]);
                                dpg.add_spacer(height=5)

                            if not plot.get("crops"):
                                dpg.add_spacer(height=20);
                                dpg.add_text("  Грядка порожня.\n  Виберіть насіння праворуч.", color=ui_theme.C_MUTED)
                            else:
                                for cid, cdata in plot["crops"].items():
                                    ct = CROPS_DB[cid]
                                    rem = max(0, engine.get_max_fert() - cdata.get("fert", 999))

                                    with dpg.child_window(width=-1, height=140, border=True, no_scrollbar=True):
                                        with dpg.group(horizontal=True):
                                            tc = dpg.add_text(f"[{ct['name'].upper()}]", color=ui_theme.C_GREEN);
                                            dpg.bind_item_font(tc, T.get("font_md"))
                                            dpg.add_text(f" Дає: {fmt(cdata.get('count', 1))} шт.",
                                                         color=ui_theme.C_GOLD);
                                            dpg.add_spacer(width=20)
                                            b_m_c = dpg.add_button(label="MAX UPG (К-ть+Шв)", tag=f"btn_upg_max_{cid}",
                                                                   user_data=cid,
                                                                   callback=wrap_action(engine.upg_crop_max, True))
                                            dpg.bind_item_theme(b_m_c, T["btn_gold"])

                                        with dpg.group(horizontal=True):
                                            dpg.add_text("Вода:", color=ui_theme.C_MUTED);
                                            dpg.add_text("", tag=f"crop_cons_{cid}", color=ui_theme.C_BLUE)
                                            if rem > 0: dpg.add_text(f" | Добр: {rem}", color=ui_theme.C_GOLD)

                                        dpg.add_separator()
                                        with dpg.group(horizontal=True):
                                            b_c = dpg.add_button(label="Саджанці", tag=f"btn_upg_c_{cid}", width=115,
                                                                 height=45, user_data=(cid, 'count'),
                                                                 callback=wrap_action(engine.upg_crop_stat, True))
                                            b_s = dpg.add_button(label="Швидкість", tag=f"btn_upg_s_{cid}", width=115,
                                                                 height=45, user_data=(cid, 'speed'),
                                                                 callback=wrap_action(engine.upg_crop_stat, True))
                                            b_p = dpg.add_button(label="Ціна", tag=f"btn_upg_p_{cid}", width=115,
                                                                 height=45, user_data=(cid, 'price'),
                                                                 callback=wrap_action(engine.upg_crop_stat, True))
                            dpg.add_spacer(height=10)

                        with dpg.child_window(border=False, height=-1):
                            dpg.add_text("[ СТАН ҐРУНТУ ]", color=ui_theme.C_MUTED);
                            dpg.add_text("", tag="plot_txt_hum", color=ui_theme.C_BLUE)
                            pb = dpg.add_progress_bar(tag="plot_bar", width=-1, height=20);
                            dpg.bind_item_theme(pb, T["pb_blue"]);
                            dpg.add_spacer(height=10)

                            all_fert = True
                            if plot.get("crops"):
                                for cdata in plot["crops"].values():
                                    if engine.get_max_fert() - cdata.get("fert", 999) <= 0: all_fert = False

                            if plot.get("crops") and not all_fert:
                                bf = dpg.add_button(label="УДОБРИТИ ҐРУНТ", tag="btn_fert_plot", width=-1, height=55,
                                                    callback=wrap_action(engine.fert_plot, True))
                            else:
                                if plot.get("crops"): dpg.add_text("Ґрунт удобрений!", color=ui_theme.C_GOLD)

                            dpg.add_spacer(height=10);
                            dpg.add_separator();
                            dpg.add_spacer(height=10)

                            dpg.add_text("[ МАГАЗИН НАСІННЯ ]", color=ui_theme.C_MUTED)
                            avail = engine.unlocked_crops
                            for cid in avail:
                                if cid not in plot.get("crops", {}):
                                    cost = CROPS_DB[cid]['seed_cost']
                                    bp = dpg.add_button(label=f"Посадити: {CROPS_DB[cid]['name']}\n({fmt(cost)} $)",
                                                        tag=f"btn_plant_{cid}", width=-1, height=45, user_data=cid,
                                                        callback=wrap_action(engine.plant_crop, True))

                            for cid, c_info in CROPS_DB.items():
                                if cid not in avail:
                                    parent_id = next((k for k, v in CROPS_DB.items() if v.get("nxt") == cid), None)
                                    if parent_id and parent_id in avail:
                                        dpg.add_spacer(height=10);
                                        dpg.add_text("Наступне відкриття:", color=ui_theme.C_MUTED);
                                        dpg.add_text(f"[{c_info['name']}]", color=ui_theme.C_RED)
                                        req_count = CROPS_DB[parent_id]['unl']
                                        max_c = max([p.get("crops", {}).get(parent_id, {}).get("count", 0) for p in
                                                     engine.gh.values()] + [0])
                                        dpg.add_text(
                                            f"> Врожай [{CROPS_DB[parent_id]['name']}]: {fmt(max_c)}/{fmt(req_count)}",
                                            color=ui_theme.C_GREEN if max_c >= req_count else ui_theme.C_RED)
                                        req_b = c_info.get("req_boss")
                                        if req_b:
                                            kills = engine.boss_kills.get(req_b, 0)
                                            dpg.add_text(
                                                f"> Бос {BOSS_DB[req_b]['name']}: {'Вбито' if kills > 0 else 'Ні'}",
                                                color=ui_theme.C_GREEN if kills > 0 else ui_theme.C_RED)
                                        break

    def guide_click_handler():
        engine.guide_clicks = getattr(engine, 'guide_clicks', 0) + 1
        if engine.guide_clicks >= 2:
            engine.guide_hidden = True
            engine.save_game();
            build_tabs()
        else:
            dpg.configure_item("btn_guide_hide", label="Натисніть ще раз для підтвердження")

    def build_tabs():
        utils = {'fmt': fmt, 'get_key_name': get_key_name, 'ACTION_NAMES': ACTION_NAMES,
                 'binding_action': binding_action}
        callbacks = {'wrap_action': wrap_action, 'guide_click': guide_click_handler, 'start_binding': start_binding,
                     'build_settings_tab': build_settings_tab}
        ui_tabs.render_tabs(engine, T, callbacks, utils)

    # --- 6. ВІКНА ---
    with dpg.window(tag="Console Window", label="Developer Analytics", width=600, height=400, show=False,
                    pos=(340, 160), no_collapse=True):
        with dpg.child_window(tag="console_log", height=-35, border=True):
            dpg.add_text("AGRO-RPG Analytics initialized... Введіть 'help'", color=ui_theme.C_MUTED)
        dpg.add_input_text(tag="console_input", width=-1, hint="Введіть команду тут... (Enter для відправки)",
                           on_enter=True, callback=execute_command)

    with dpg.window(tag="Menu Window", show=True):
        pass

    with dpg.window(tag="Primary Window", show=False):
        # ІДЕАЛЬНИЙ HUD 120px БЕЗ СКРОЛУ
        with dpg.child_window(height=120, border=True, no_scrollbar=True):
            with dpg.table(header_row=False, borders_innerV=False, resizable=False):
                dpg.add_table_column(init_width_or_weight=0.25)
                dpg.add_table_column(init_width_or_weight=0.375)
                dpg.add_table_column(init_width_or_weight=0.375)

                with dpg.table_row():
                    with dpg.group():
                        dpg.add_text("ФІНАНСИ", color=ui_theme.C_MUTED)
                        tc = dpg.add_text("0", tag="hud_coins", color=ui_theme.C_GOLD)
                        if "font_lg" in T: dpg.bind_item_font(tc, T["font_lg"])

                    with dpg.group():
                        dpg.add_text("СТАН ГЕРОЯ", color=ui_theme.C_MUTED)
                        pb_hp = dpg.add_progress_bar(tag="hud_hp_bar", overlay="100 / 100", width=-1, height=25)
                        dpg.bind_item_theme(pb_hp, T["pb_red"])

                    with dpg.group():
                        dpg.add_text("ДОСВІД (XP)", color=ui_theme.C_MUTED)
                        pb_xp = dpg.add_progress_bar(tag="hud_xp_bar", overlay="Рівень 1", width=-1, height=25)
                        dpg.bind_item_theme(pb_xp, T["pb_blue"])

            dpg.add_spacer(height=2)
            pb_water = dpg.add_progress_bar(tag="global_water_bar", overlay="0 / 0 л", width=-1, height=20)
            dpg.bind_item_theme(pb_water, T["pb_blue"])
            dpg.add_spacer(height=2)
            dpg.add_text(">> Завантаження...", tag="ui_status", color=ui_theme.C_GOLD)

        dpg.add_spacer(height=5)

        with dpg.table(header_row=False, borders_innerV=True, resizable=True, policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column(init_width_or_weight=0.18);
            dpg.add_table_column(init_width_or_weight=0.45);
            dpg.add_table_column(init_width_or_weight=0.37)

            with dpg.table_row():
                with dpg.child_window(border=False, height=-1):
                    dpg.add_text("ЛОКАЦІЇ", color=ui_theme.C_MUTED);
                    dpg.add_separator()
                    dpg.add_button(label="Насосна Станція", tag="nav_pump", width=-1, height=50, user_data="pump",
                                   callback=wrap_action(set_location))
                    dpg.add_spacer(height=10)
                    for loc in ["crop_a", "crop_b", "crop_c", "crop_d", "crop_e", "crop_f"]:
                        dpg.add_button(label=f"Грядка {loc[-1].upper()}", tag=f"nav_{loc}", width=-1, height=50,
                                       user_data=loc, callback=wrap_action(set_location))
                        dpg.add_spacer(height=2)
                    dpg.add_spacer(height=20)
                    dpg.add_separator()
                    b_fa = dpg.add_button(label="УДОБРИТИ ВСІ", tag="btn_fert_all", width=-1, height=50,
                                          callback=wrap_action(engine.fert_all, True))
                    dpg.bind_item_theme(b_fa, T["btn_gold"])
                    dpg.add_spacer(height=20)
                    b_s = dpg.add_button(label="ЗБЕРЕГТИ ТА ВИЙТИ", width=-1, height=50,
                                         callback=lambda: [engine.save_game(), engine.__setattr__('save_slot', None),
                                                           dpg.hide_item("Primary Window"), set_menu_state("main"),
                                                           dpg.show_item("Menu Window")])
                    dpg.bind_item_theme(b_s, T["btn_red"])

                with dpg.child_window(border=False, height=-1, tag="center_panel"): pass
                with dpg.child_window(border=False, height=-1):
                    with dpg.group(tag="tab_group_container"): pass

    dpg.create_viewport(title='AGRO-RPG: IMPERIA', width=1280, height=720)
    dpg.setup_dearpygui()
    dpg.show_viewport()

    build_main_menu()
    dpg.set_primary_window("Menu Window", True)

    # ==========================================
    # 7. БЕЗПЕЧНІ ОБГОРТКИ ДЛЯ ОНОВЛЕННЯ 60FPS
    # ==========================================
    def safe_cfg(item, **kwargs):
        try:
            dpg.configure_item(item, **kwargs)
        except Exception:
            pass

    def safe_set(item, val):
        try:
            dpg.set_value(item, val)
        except Exception:
            pass

    def safe_theme(item, theme):
        try:
            dpg.bind_item_theme(item, theme)
        except Exception:
            pass

    last_tick = time.time()

    while dpg.is_dearpygui_running():
        now = time.time()

        if now - last_tick >= 1.0:
            engine.tick()
            last_tick = now

        if engine.save_slot is not None:
            active_loc = engine.curr_loc

            # Глобальна вода
            mx_b = 500 + (engine.pump.get("lvl_max", 1) - 1) * GAME_CONFIG["pump_max_add"]
            pump_acc = engine.pump.get("acc", 0)
            if dpg.does_item_exist("global_water_bar"):
                safe_set("global_water_bar", pump_acc / mx_b if mx_b > 0 else 0)
                tot_cons = sum(
                    engine.get_water_cons(c, cd.get("count", 1), cd.get("speed", 1)) for p in engine.gh.values() if
                    p.get("crops") for c, cd in p["crops"].items())
                net_flow = engine.get_auto_pump_flow() + engine.pump.get("auto_bonus", 0) - tot_cons
                flow_str = f"{'+' if net_flow >= 0 else ''}{net_flow:.1f} л/с"
                safe_cfg("global_water_bar", overlay=f"В баку: {fmt(int(pump_acc))} / {fmt(mx_b)} л  [{flow_str}]")
            else:
                tot_cons = 0;
                net_flow = 0

            if active_loc == "pump":
                pump_theme = T.get("btn_active_nav", T["btn_blue"])
            elif pump_acc <= 0 and net_flow < 0:
                pump_theme = T["btn_red"]
            elif net_flow < 0:
                pump_theme = T["btn_yellow"]
            else:
                pump_theme = T["btn_gray"]

            safe_theme("nav_pump", pump_theme)

            for loc in ["crop_a", "crop_b", "crop_c", "crop_d", "crop_e", "crop_f"]:
                plot = engine.gh[loc]
                if active_loc == loc:
                    p_theme = T.get("btn_active_nav", T["btn_green"])
                elif not plot.get("crops"):
                    p_theme = T["btn_gray"]
                else:
                    tot_buf = plot.get("buf", 0)
                    all_fert = all(engine.get_max_fert() - cd.get("fert", 999) > 0 for cd in plot["crops"].values())
                    if tot_buf <= 0:
                        p_theme = T["btn_red"]
                    elif not all_fert:
                        p_theme = T["btn_yellow"]
                    else:
                        p_theme = T["btn_green"]
                safe_theme(f"nav_{loc}", p_theme)

            if dpg.does_item_exist("btn_fert_all"):
                cost_fa = engine.get_fert_all_cost()
                if cost_fa > 0:
                    if engine.coins >= cost_fa:
                        safe_cfg("btn_fert_all", label=f"УДОБРИТИ ВСІ\n({fmt(cost_fa)} $)")
                        safe_theme("btn_fert_all", T["btn_gold"])
                    else:
                        safe_cfg("btn_fert_all", label=f"Мало $\n({fmt(cost_fa)})")
                        safe_theme("btn_fert_all", T["btn_red"])
                else:
                    safe_cfg("btn_fert_all", label="УДОБРИТИ ВСІ\n(Немає рослин)")
                    safe_theme("btn_fert_all", T["btn_gray"])

            safe_set("hud_coins", f"$ {fmt(engine.coins)}")
            safe_set("ui_status", f">> {engine.status_msg}")

            if dpg.does_item_exist("hud_hp_bar"):
                safe_set("hud_hp_bar", engine.stats['hp'] / engine.stats['max_hp'] if engine.stats['max_hp'] > 0 else 0)
                safe_cfg("hud_hp_bar",
                         overlay=f"ХП: {fmt(engine.stats['hp'])} / {fmt(engine.stats['max_hp'])}  |  Урон: {fmt(engine.stats['dmg'])}  |  Броня: {fmt(engine.stats['armor'])}")

            if dpg.does_item_exist("hud_xp_bar"):
                req_xp = engine.get_req_xp()
                safe_set("hud_xp_bar", engine.stats['xp'] / req_xp if req_xp > 0 else 0)
                safe_cfg("hud_xp_bar",
                         overlay=f"Рівень: {engine.stats['lvl']}  ({fmt(engine.stats['xp'])}/{fmt(req_xp)} XP)")

            inv_keys = list(CROPS_DB.keys()) + [b["loot"] for b in BOSS_DB.values()]
            for cid in inv_keys:
                if dpg.does_item_exist(f"tbl_inv_{cid}"):
                    cur_amt = engine.inv.get(cid, 0)
                    safe_set(f"tbl_inv_{cid}", str(fmt(cur_amt)))
                    pr = engine.get_crop_price(cid) if cid in CROPS_DB else next(
                        (b["price"] for b in BOSS_DB.values() if b["loot"] == cid), 50)
                    safe_set(f"tbl_prc_{cid}", f"{fmt(pr)} $")
                    total_val = cur_amt * pr
                    if cur_amt > 0:
                        safe_cfg(f"btn_sell_all_{cid}", label=f"Всі (+{fmt(total_val)} $)")
                    else:
                        safe_cfg(f"btn_sell_all_{cid}", label="Всі")

            for bid, b in BOSS_DB.items():
                if dpg.does_item_exist(f"btn_boss_start_{bid}"):
                    kills = engine.boss_kills.get(bid, 0)
                    hp_actual = int(b['hp'] * (1.0 + kills * GAME_CONFIG["boss_hp_growth"]))
                    safe_cfg(f"btn_boss_start_{bid}", label=f"Бос: {b['name']} (ХП: {fmt(hp_actual)})")

                fid = b["loot"]
                if dpg.does_item_exist(f"tbl_farm_stat_{fid}"):
                    lvl = engine.farms.get(fid, {"lvl": 0})["lvl"]
                    cost = (lvl ** 2) + (11 * lvl) + 10
                    cur_amt = engine.inv.get(fid, 0)
                    safe_set(f"tbl_farm_stat_{fid}", f"+{lvl} шт / {engine.farms.get(fid, {}).get('time', 6.0):.1f}с")
                    safe_set(f"tbl_farm_avail_{fid}", f"{fmt(cur_amt)} / {fmt(cost)}")
                    safe_cfg(f"tbl_farm_avail_{fid}", color=ui_theme.C_GREEN if cur_amt >= cost else ui_theme.C_RED)

                    if dpg.does_item_exist(f"tbl_farm_btn_{fid}"):
                        if cur_amt >= cost:
                            safe_cfg(f"tbl_farm_btn_{fid}", label=f"UPG ({fmt(cost)})")
                            safe_theme(f"tbl_farm_btn_{fid}", T["btn_blue"])
                        else:
                            safe_cfg(f"tbl_farm_btn_{fid}", label="Мало луту")
                            safe_theme(f"tbl_farm_btn_{fid}", T["btn_red"])

            for rec in POTIONS_DB + EQUIP_DB:
                for k, v in rec['req'].items():
                    tag = f"craft_req_{rec['id']}_{k}"
                    if dpg.does_item_exist(tag):
                        cur_inv = engine.inv.get(k, 0)
                        n_str = CROPS_DB.get(k, {}).get('name', k)[:4]
                        safe_set(tag, f"{n_str}: {fmt(cur_inv)}/{fmt(v)} ")
                        safe_cfg(tag, color=ui_theme.C_GREEN if cur_inv >= v else ui_theme.C_RED)
                if dpg.does_item_exist(f"btn_craft_{rec['id']}"):
                    possible = [engine.inv.get(k, 0) // v for k, v in rec["req"].items() if v > 0]
                    max_possible = min(possible) if possible else 0
                    if max_possible >= 1:
                        safe_cfg(f"btn_craft_{rec['id']}", label="Створити 1")
                        safe_theme(f"btn_craft_{rec['id']}", T["btn_green"])

                        safe_cfg(f"btn_craft_all_{rec['id']}", label=f"На Всі ({max_possible})")
                        safe_theme(f"btn_craft_all_{rec['id']}", T["btn_blue"])
                    else:
                        safe_cfg(f"btn_craft_{rec['id']}", label="Мало рес.")
                        safe_theme(f"btn_craft_{rec['id']}", T["btn_red"])

                        safe_cfg(f"btn_craft_all_{rec['id']}", label="На Всі")
                        safe_theme(f"btn_craft_all_{rec['id']}", T["btn_gray"])

            for g in GLOBAL_UPGRADES:
                btn_tag = f"btn_glob_{g['id']}"
                if dpg.does_item_exist(btn_tag):
                    if g['id'] in engine.bought_globals:
                        safe_cfg(btn_tag, label="КУПЛЕНО")
                        safe_theme(btn_tag, T["btn_gray"])
                    elif engine.coins >= g['cost']:
                        safe_cfg(btn_tag, label=f"Купити\n{fmt(g['cost'])} $")
                        safe_theme(btn_tag, T["btn_blue"])
                    else:
                        safe_cfg(btn_tag, label=f"Мало $\n({fmt(g['cost'])})")
                        safe_theme(btn_tag, T["btn_red"])

            if engine.active_boss and dpg.does_item_exist("center_panel"):
                b = BOSS_DB.get(engine.active_boss, {})
                hp_actual = int(
                    b['hp'] * (1.0 + engine.boss_kills.get(engine.active_boss, 0) * GAME_CONFIG["boss_hp_growth"]))
                if dpg.does_item_exist("boss_hp_bar"):
                    safe_set("boss_hp_bar", engine.boss_hp / hp_actual if hp_actual > 0 else 0)
                    safe_cfg("boss_hp_bar", overlay=f"ХП: {fmt(engine.boss_hp)} / {fmt(hp_actual)}")
                if dpg.does_item_exist("btn_boss_attack"):
                    rem = GAME_CONFIG["boss_cd"] - (
                                time.time() - getattr(engine, 'boss_cd_until', 0) - GAME_CONFIG["boss_cd"])
                    if time.time() < getattr(engine, 'boss_cd_until', 0):
                        rem_cd = getattr(engine, 'boss_cd_until', 0) - time.time()
                        safe_cfg("btn_boss_attack", label=f"КД: {rem_cd:.1f}с")
                        safe_theme("btn_boss_attack", T["btn_gray"])
                    else:
                        safe_cfg("btn_boss_attack", label="АТАКУВАТИ!")
                        safe_theme("btn_boss_attack", T["btn_red"])

            elif engine.curr_loc == "pump":
                if dpg.does_item_exist("btn_pump_man"):
                    cost_m, nxt_m, added_m = engine.get_pump_cost_info("man", engine.upg_mult)
                    if engine.coins >= cost_m and added_m > 0:
                        safe_cfg("btn_pump_man",
                                 label=f"Ручна Сила\n(+{added_m * GAME_CONFIG['pump_man_add']} л)\n({fmt(cost_m)} $)")
                        safe_theme("btn_pump_man", T["btn_blue"])
                    else:
                        safe_cfg("btn_pump_man", label=f"Мало $\n({fmt(cost_m)})")
                        safe_theme("btn_pump_man", T["btn_red"])

                if dpg.does_item_exist("btn_pump_auto"):
                    cost_a, nxt_a, added_a = engine.get_pump_cost_info("auto", engine.upg_mult)
                    lvl_a = engine.pump.get("lvl_auto", 0)
                    add_fl = engine.get_auto_pump_flow(lvl_a + added_a) - engine.get_auto_pump_flow(lvl_a)
                    if engine.coins >= cost_a and added_a > 0:
                        safe_cfg("btn_pump_auto", label=f"Авто-Помпа\n(+{add_fl:.2f} л/с)\n({fmt(cost_a)} $)")
                        safe_theme("btn_pump_auto", T["btn_blue"])
                    else:
                        safe_cfg("btn_pump_auto", label=f"Мало $\n({fmt(cost_a)})")
                        safe_theme("btn_pump_auto", T["btn_red"])

                if dpg.does_item_exist("btn_pump_max"):
                    cost_x, nxt_x, added_x = engine.get_pump_cost_info("max", engine.upg_mult)
                    if engine.coins >= cost_x and added_x > 0:
                        safe_cfg("btn_pump_max",
                                 label=f"Об'єм Бака\n(+{added_x * GAME_CONFIG['pump_max_add']} л)\n({fmt(cost_x)} $)")
                        safe_theme("btn_pump_max", T["btn_blue"])
                    else:
                        safe_cfg("btn_pump_max", label=f"Мало $\n({fmt(cost_x)})")
                        safe_theme("btn_pump_max", T["btn_red"])

            elif engine.curr_loc.startswith("crop_") and dpg.does_item_exist("plot_bar"):
                plot = engine.gh[engine.curr_loc]
                if plot.get("crops"):
                    for cid, cdata in plot["crops"].items():
                        if dpg.does_item_exist(f"btn_upg_c_{cid}"):
                            cur_c = cdata.get('count', 1)
                            cost_c, nxt_c, _ = engine.get_multi_cost_info(cid, 'count', engine.upg_mult)

                            if engine.coins >= cost_c:
                                safe_cfg(f"btn_upg_c_{cid}", label=f"Саджанці -> {fmt(nxt_c)}\n({fmt(cost_c)} $)")
                                safe_theme(f"btn_upg_c_{cid}", T["btn_blue"])
                            else:
                                safe_cfg(f"btn_upg_c_{cid}", label=f"Мало $\n({fmt(cost_c)})")
                                safe_theme(f"btn_upg_c_{cid}", T["btn_red"])

                        if dpg.does_item_exist(f"btn_upg_s_{cid}"):
                            spd = cdata.get('speed', 1)
                            cost_s, nxt_s, added_s = engine.get_multi_cost_info(cid, 'speed', engine.upg_mult)
                            nxt_time = engine.get_crop_time(cid, nxt_s)

                            if engine.get_crop_time(cid, spd) <= CROPS_DB[cid].get("time", 5.0) * 0.1001:
                                pass
                            elif engine.coins >= cost_s:
                                safe_cfg(f"btn_upg_s_{cid}", label=f"Шв. -> {nxt_time:.2f}с\n({fmt(cost_s)} $)")
                                safe_theme(f"btn_upg_s_{cid}", T["btn_blue"])
                            else:
                                safe_cfg(f"btn_upg_s_{cid}", label=f"Мало $\n({fmt(cost_s)})")
                                safe_theme(f"btn_upg_s_{cid}", T["btn_red"])

                        if dpg.does_item_exist(f"btn_upg_p_{cid}"):
                            pr = engine.crop_prices.get(cid, 1)
                            cost_p, nxt_lvl_p, _ = engine.get_multi_cost_info(cid, 'price', engine.upg_mult)
                            nxt_p_val = engine.get_crop_price(cid) + (CROPS_DB[cid].get('p_step', 2) * engine.upg_mult)

                            if engine.coins >= cost_p:
                                safe_cfg(f"btn_upg_p_{cid}", label=f"Ціна -> {fmt(nxt_p_val)} $\n({fmt(cost_p)} $)")
                                safe_theme(f"btn_upg_p_{cid}", T["btn_blue"])
                            else:
                                safe_cfg(f"btn_upg_p_{cid}", label=f"Мало $\n({fmt(cost_p)})")
                                safe_theme(f"btn_upg_p_{cid}", T["btn_red"])

                    if dpg.does_item_exist("btn_fert_plot"):
                        cost_fp = engine.get_fert_cost(plot)
                        max_f = engine.get_max_fert()
                        if engine.coins >= cost_fp:
                            safe_cfg("btn_fert_plot",
                                     label=f"УДОБРИТИ ({fmt(cost_fp)} $)\n[Швидкість x2 на {max_f} зборів]")
                            safe_theme("btn_fert_plot", T["btn_red"])
                        else:
                            safe_cfg("btn_fert_plot", label=f"Мало $\n({fmt(cost_fp)})")
                            safe_theme("btn_fert_plot", T["btn_gray"])

                for cid in engine.unlocked_crops:
                    if dpg.does_item_exist(f"btn_plant_{cid}"):
                        cost = CROPS_DB[cid]['seed_cost']
                        if engine.coins >= cost:
                            safe_cfg(f"btn_plant_{cid}", label=f"Посадити: {CROPS_DB[cid]['name']}\n({fmt(cost)} $)")
                            safe_theme(f"btn_plant_{cid}", T["btn_green"])
                        else:
                            safe_cfg(f"btn_plant_{cid}", label=f"Мало $\n({fmt(cost)})")
                            safe_theme(f"btn_plant_{cid}", T["btn_red"])

        dpg.render_dearpygui_frame()

    dpg.destroy_context()