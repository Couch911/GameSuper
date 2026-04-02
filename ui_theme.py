# ==========================================
# ui_theme.py - ВІДДІЛЕНИЙ ФАЙЛ СТИЛІВ
# ==========================================
import dearpygui.dearpygui as dpg
import os

# --- ГЛОБАЛЬНА ПАЛІТРА ---
C_BG = (15, 18, 25)
C_PANEL = (25, 28, 40)
C_BORDER = (45, 50, 70)
C_TEXT = (240, 240, 245)
C_MUTED = (140, 145, 160)
C_GOLD = (245, 205, 50)
C_BLUE = (60, 160, 230)
C_GREEN = (50, 210, 120)
C_RED = (240, 80, 70)
C_PURPLE = (170, 100, 200)
C_YELLOW = (230, 160, 20)


def create_btn_theme(base_c, hover_c, text_c=(255, 255, 255)):
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button, base_c)
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, hover_c)
            dpg.add_theme_color(dpg.mvThemeCol_Text, text_c)
    return t


def create_pb_theme(color):
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvProgressBar):
            dpg.add_theme_color(dpg.mvThemeCol_PlotHistogram, color)
    return t


def init_themes():
    """Створює і повертає словник усіх необхідних тем та шрифтів"""
    themes = {}

    # 1. ШРИФТИ
    with dpg.font_registry():
        font_path = "C:/Windows/Fonts/arialbd.ttf"
        if not os.path.exists(font_path): font_path = "C:/Windows/Fonts/arial.ttf"
        try:
            with dpg.font(font_path, 14) as themes["font_sm"]:
                dpg.add_font_range_hint(dpg.mvFontRangeHint_Cyrillic)
            with dpg.font(font_path, 17) as themes["font_md"]:
                dpg.add_font_range_hint(dpg.mvFontRangeHint_Cyrillic)
            with dpg.font(font_path, 32) as themes["font_lg"]:
                dpg.add_font_range_hint(dpg.mvFontRangeHint_Cyrillic)
            dpg.bind_font(themes["font_md"])
        except:
            pass

    # 2. ГЛОБАЛЬНИЙ СТИЛЬ ВІКОН
    with dpg.theme() as global_theme:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, C_BG)
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, C_PANEL)
            dpg.add_theme_color(dpg.mvThemeCol_Border, C_BORDER)
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 6)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 4)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 12, 12)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 8, 8)
            dpg.add_theme_color(dpg.mvThemeCol_TableHeaderBg, (35, 40, 55))
            dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, C_BG)
            dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, C_PANEL)
            dpg.add_theme_color(dpg.mvThemeCol_Text, C_TEXT)
    dpg.bind_theme(global_theme)

    # 3. КНОПКИ
    themes["btn_green"] = create_btn_theme((46, 170, 100), (39, 140, 80))
    themes["btn_blue"] = create_btn_theme((41, 128, 185), (35, 110, 160))
    themes["btn_red"] = create_btn_theme((190, 60, 50), (160, 50, 40))
    themes["btn_gray"] = create_btn_theme((60, 65, 80), (80, 85, 100))
    themes["btn_gold"] = create_btn_theme(C_YELLOW, (250, 180, 30), (20, 20, 20))
    themes["btn_yellow"] = create_btn_theme(C_YELLOW, (200, 140, 20))
    # === ДОДАНО ФІОЛЕТОВУ КНОПКУ ===
    themes["btn_purple"] = create_btn_theme((142, 68, 173), (155, 89, 182))

    # 4. СМУГИ ПРОГРЕСУ
    themes["pb_blue"] = create_pb_theme(C_BLUE)
    themes["pb_red"] = create_pb_theme(C_RED)

    return themes