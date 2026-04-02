# ==========================================
# ui_tabs.py - ПРАВА ПАНЕЛЬ ТА ВКЛАДКИ
# ==========================================
import dearpygui.dearpygui as dpg
import os
from data import CROPS_DB, BOSS_DB, POTIONS_DB, EQUIP_DB, GLOBAL_UPGRADES
import ui_theme


def render_tabs(engine, T, callbacks, utils):
    fmt = utils['fmt']
    wrap_action = callbacks['wrap_action']
    get_key_name = utils['get_key_name']
    ACTION_NAMES = utils['ACTION_NAMES']
    binding_action = utils['binding_action']

    if dpg.does_item_exist("tab_group_container"):
        dpg.delete_item("tab_group_container", children_only=True)

        with dpg.tab_bar(parent="tab_group_container", tag="main_tab_bar"):

            if not engine.guide_hidden:
                with dpg.tab(label="Довідник", tag="tab_guide"):
                    dpg.add_spacer(height=10)
                    dpg.add_text("ЯК ГРАТИ В AGRO-RPG:", color=ui_theme.C_GOLD)
                    dpg.add_separator()
                    dpg.add_text("1. ВОДА (Насос):", color=ui_theme.C_BLUE)
                    dpg.add_text("Рослинам потрібна вода. Перейдіть на Насосну Станцію\nі натисніть 'Качати Воду'.",
                                 color=ui_theme.C_MUTED)
                    dpg.add_spacer(height=10)
                    dpg.add_text("2. ПОСАДКА:", color=ui_theme.C_GREEN)
                    dpg.add_text(
                        "Перейдіть на Грядку, купіть насіння справа.\nКоли рослина виросте, вона автоматично потрапить\nу ваш Склад.",
                        color=ui_theme.C_MUTED)
                    dpg.add_spacer(height=10)
                    dpg.add_text("3. ПРОГРЕС:", color=ui_theme.C_PURPLE)
                    dpg.add_text(
                        "Продавайте врожай. Купуйте апгрейди на рослини.\nЩоб відкрити нові культури, зберіть певну кількість\nпопередніх і переможіть Боса на Арені.",
                        color=ui_theme.C_MUTED)
                    dpg.add_spacer(height=20)
                    b_g = dpg.add_button(label="ЗРОЗУМІЛО! (Приховати це вікно)", tag="btn_guide_hide", width=-1,
                                         height=50, callback=callbacks['guide_click'])
                    dpg.bind_item_theme(b_g, T["btn_gold"])

            with dpg.tab(label="Склад", tag="tab_market"):
                dpg.add_spacer(height=5)
                with dpg.group(horizontal=True):
                    b_sa = dpg.add_button(label="Продати весь Врожай", width=250, height=45,
                                          callback=wrap_action(engine.sell_all_crops));
                    dpg.bind_item_theme(b_sa, T["btn_green"])
                    b_sl = dpg.add_button(label="Продати весь Лут", width=250, height=45,
                                          callback=wrap_action(engine.sell_all_loot));
                    dpg.bind_item_theme(b_sl, T["btn_purple"])
                dpg.add_spacer(height=10)

                with dpg.table(header_row=True, borders_innerH=True, row_background=True,
                               policy=dpg.mvTable_SizingStretchProp):
                    dpg.add_table_column(label="Ресурс", init_width_or_weight=0.3);
                    dpg.add_table_column(label="К-ть", init_width_or_weight=0.1)
                    dpg.add_table_column(label="Ціна", init_width_or_weight=0.1);
                    dpg.add_table_column(label="Продати шт", init_width_or_weight=0.2)
                    dpg.add_table_column(label="Продати Все", init_width_or_weight=0.3)

                    inv_keys = list(CROPS_DB.keys()) + [b["loot"] for b in BOSS_DB.values()]
                    for cid in inv_keys:
                        if cid in CROPS_DB:
                            n = CROPS_DB[cid]["name"]; col = ui_theme.C_GREEN
                        else:
                            n = next((b["loot_name"] for b in BOSS_DB.values() if b["loot"] == cid),
                                     cid); col = ui_theme.C_PURPLE
                        with dpg.table_row():
                            dpg.add_text(n, color=col)
                            dpg.add_text("0", tag=f"tbl_inv_{cid}");
                            dpg.add_text("0", tag=f"tbl_prc_{cid}", color=ui_theme.C_GOLD)
                            with dpg.group(horizontal=True):
                                dpg.add_input_int(tag=f"inp_sell_{cid}", default_value=1, width=50, min_value=1,
                                                  min_clamped=True, step=0)
                                b_s = dpg.add_button(label="ОК", user_data=cid, callback=lambda s, a, u: engine.sell(u,
                                                                                                                     dpg.get_value(
                                                                                                                         f"inp_sell_{u}")))
                                dpg.bind_item_theme(b_s, T["btn_gray"])
                            b_a = dpg.add_button(label="Всі", tag=f"btn_sell_all_{cid}", width=-1,
                                                 user_data=(cid, "all"), callback=wrap_action(engine.sell))

            with dpg.tab(label="Генератори", tag="tab_farms"):
                dpg.add_spacer(height=5)
                with dpg.table(header_row=True, borders_innerH=True, row_background=True,
                               policy=dpg.mvTable_SizingStretchProp):
                    dpg.add_table_column(label="Ресурс", init_width_or_weight=0.2);
                    dpg.add_table_column(label="Генерація", init_width_or_weight=0.3)
                    dpg.add_table_column(label="Маєте / Треба", init_width_or_weight=0.3);
                    dpg.add_table_column(label="Дія", init_width_or_weight=0.2)
                    for bid, b in BOSS_DB.items():
                        fid = b["loot"]
                        with dpg.table_row():
                            dpg.add_text(b["loot_name"], color=ui_theme.C_PURPLE)
                            dpg.add_text("", tag=f"tbl_farm_stat_{fid}", color=ui_theme.C_GREEN)
                            dpg.add_text("", tag=f"tbl_farm_avail_{fid}")
                            b_f = dpg.add_button(label="UPG", tag=f"tbl_farm_btn_{fid}", width=-1, user_data=(fid, fid),
                                                 callback=wrap_action(engine.upg_farm))

            with dpg.tab(label="Боси", tag="tab_boss"):
                dpg.add_spacer(height=5);
                dpg.add_text("Обережно! Боси завдають шкоди.", color=ui_theme.C_RED)
                for bid, b in BOSS_DB.items():
                    bb = dpg.add_button(label=f"Бос: {b['name']}", tag=f"btn_boss_start_{bid}", width=-1, height=45,
                                        user_data=bid, callback=wrap_action(engine.start_boss, True))
                    dpg.bind_item_theme(bb, T["btn_red"])

            with dpg.tab(label="Кузня", tag="tab_craft"):
                dpg.add_spacer(height=5)
                for rec in POTIONS_DB + EQUIP_DB:
                    with dpg.group():
                        with dpg.group(horizontal=True):
                            with dpg.group(width=320):
                                dpg.add_text(f"{rec['name']}", color=ui_theme.C_BLUE)
                                with dpg.group(horizontal=True):
                                    dpg.add_text("[", color=ui_theme.C_MUTED)
                                    for k, v in rec['req'].items(): dpg.add_text("", tag=f"craft_req_{rec['id']}_{k}")
                                    dpg.add_text("]", color=ui_theme.C_MUTED)
                            with dpg.group(horizontal=True):
                                b_c1 = dpg.add_button(label="Створити 1", tag=f"btn_craft_{rec['id']}", width=100,
                                                      height=40, user_data=rec, callback=wrap_action(engine.craft))
                                b_cm = dpg.add_button(label="На Всі", tag=f"btn_craft_all_{rec['id']}", width=100,
                                                      height=40, user_data=(rec, True),
                                                      callback=wrap_action(engine.craft))
                        dpg.add_spacer(height=5);
                        dpg.add_separator();
                        dpg.add_spacer(height=5)

            with dpg.tab(label="Глобал", tag="tab_global"):
                dpg.add_spacer(height=5)
                for g in GLOBAL_UPGRADES:
                    with dpg.group(tag=f"glob_grp_{g['id']}"):
                        with dpg.group(horizontal=True):
                            bg = dpg.add_button(label="Купити", tag=f"btn_glob_{g['id']}", width=120, height=50,
                                                user_data=g['id'], callback=wrap_action(engine.buy_global))
                            with dpg.group():
                                dpg.add_text(g["name"], color=ui_theme.C_GOLD);
                                dpg.add_text(g["desc"], color=ui_theme.C_TEXT)
                        dpg.add_separator()

            with dpg.tab(label="Опції ⚙️", tag="tab_settings"):
                dpg.add_spacer(height=5)
                with dpg.group(tag="settings_container"): pass
                callbacks['build_settings_tab']()