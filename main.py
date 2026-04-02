# ==========================================
# main.py - ІГРОВИЙ РУШІЙ (LOGIC ONLY)
# ==========================================
import time
import random
import saves
from data import CROPS_DB, BOSS_DB, POTIONS_DB, EQUIP_DB, GLOBAL_UPGRADES, GAME_CONFIG


class GameEngine:
    def __init__(self):
        self.save_slot = None
        self.status_msg = "Гра завантажена"
        self.unlocked_crops = ["lettuce"]
        self.guide_hidden = False
        self.guide_clicks = 0
        self.bought_globals = []
        self.upg_mult = 1
        self.boss_cd_until = 0.0

        self.keys = {
            "nav_pump": 48, "nav_crop_a": 49, "nav_crop_b": 50, "nav_crop_c": 51,
            "nav_crop_d": 52, "nav_crop_e": 53, "nav_crop_f": 54, "tab_market": 81,
            "tab_farms": 87, "tab_boss": 69, "tab_craft": 82, "tab_global": 84,
            "act_fert_all": 70
        }

    def new_game(self, slot, name):
        self.save_slot = slot
        self.coins = 50
        self.passive_inc = 1
        self.stats = {"max_hp": 100, "hp": 100, "dmg": 1, "armor": 0, "lvl": 1, "xp": 0}

        self.boss_loot_keys = [b["loot"] for b in BOSS_DB.values()]
        all_inv_keys = list(CROPS_DB.keys()) + self.boss_loot_keys + ["heal_pot"]

        self.farms = {k: {"lvl": 0, "time": 6.0, "tick": 0.0} for k in self.boss_loot_keys}
        self.inv = {k: 0 for k in all_inv_keys}
        self.pump = {"acc": 0, "max": 500, "lvl_man": 1, "lvl_auto": 0, "lvl_max": 1, "auto_bonus": 0}
        self.gh = {f"crop_{l}": {"name": f"Грядка {l.upper()}", "crops": {}, "hum": 60.0, "buf": 0} for l in
                   ['a', 'b', 'c', 'd', 'e', 'f']}

        self.crop_prices = {k: 1 for k in CROPS_DB}
        self.boss_kills = {}
        self.curr_loc = "pump"
        self.active_boss = None
        self.boss_hp = 0
        self.boss_started = False
        self.unlocked_crops = ["lettuce"]
        self.guide_hidden = False
        self.guide_clicks = 0
        self.bought_globals = []
        self.upg_mult = 1
        self.boss_cd_until = 0.0

        self.status_msg = f"Створено ферму: {name}!"
        self.save_game(name)

    def load_save(self, slot):
        self.save_slot = slot
        self.coins = 50
        self.passive_inc = 1
        self.stats = {"max_hp": 100, "hp": 100, "dmg": 1, "armor": 0, "lvl": 1, "xp": 0}
        self.boss_loot_keys = [b["loot"] for b in BOSS_DB.values()]
        all_inv_keys = list(CROPS_DB.keys()) + self.boss_loot_keys + ["heal_pot"]
        self.farms = {k: {"lvl": 0, "time": 6.0, "tick": 0.0} for k in self.boss_loot_keys}
        self.inv = {k: 0 for k in all_inv_keys}
        self.pump = {"acc": 0, "max": 500, "lvl_man": 1, "lvl_auto": 0, "lvl_max": 1, "auto_bonus": 0}
        self.gh = {f"crop_{l}": {"name": f"Грядка {l.upper()}", "crops": {}, "hum": 60.0, "buf": 0} for l in
                   ['a', 'b', 'c', 'd', 'e', 'f']}
        self.crop_prices = {k: 1 for k in CROPS_DB}
        self.boss_kills = {}
        self.curr_loc = "pump"
        self.active_boss = None
        self.boss_hp = 0
        self.boss_started = False
        self.unlocked_crops = ["lettuce"]
        self.guide_hidden = False
        self.guide_clicks = 0
        self.bought_globals = []
        self.upg_mult = 1
        self.boss_cd_until = 0.0

        d = saves.load_game(slot)
        if d:
            self.coins = d.get("coins", 50)
            self.passive_inc = d.get("passive_inc", 1)
            self.stats.update(d.get("stats", {}))
            self.pump.update(d.get("pump", {}))
            self.gh.update(d.get("gh", {}))
            self.crop_prices.update(d.get("crop_prices", {}))
            self.boss_kills.update(d.get("boss_kills", {}))
            self.unlocked_crops = d.get("unlocked_crops", ["lettuce"])
            self.guide_hidden = d.get("guide_hidden", False)
            self.bought_globals = d.get("bought_globals", [])
            saved_keys = d.get("keys", {})
            for k in saved_keys: self.keys[k] = saved_keys[k]
            saved_inv = d.get("inv", {})
            for k in self.inv: self.inv[k] = saved_inv.get(k, 0)
            saved_farms = d.get("farms", {})
            for k in self.farms: self.farms[k] = saved_farms.get(k, {"lvl": 0, "time": 6.0, "tick": 0.0})

        self.status_msg = f"Всі баги фіксуються, імперія процвітає!"
        self.check_unlocks()

    def save_game(self, custom_name=None):
        if self.save_slot:
            name = custom_name if custom_name else f"Ферма {self.save_slot}"
            saves.save_game(self.save_slot, name,
                            {"coins": self.coins, "passive_inc": self.passive_inc, "stats": self.stats,
                             "farms": self.farms, "crop_prices": self.crop_prices, "boss_kills": self.boss_kills,
                             "inv": self.inv, "pump": self.pump, "gh": self.gh, "unlocked_crops": self.unlocked_crops,
                             "keys": self.keys, "guide_hidden": self.guide_hidden,
                             "bought_globals": self.bought_globals})
            self.status_msg = "Гру успішно збережено!"

    def delete_save(self, slot):
        saves.delete_save(slot)

    def get_req_xp(self):
        return 50 * (self.stats.get("lvl", 1) ** 2)

    def get_max_fert(self):
        return 10 + (self.stats.get("lvl", 1) - 1)

    def get_crop_time(self, cid, speed_lvl):
        base_t = CROPS_DB.get(cid, {}).get("time", 5.0)
        t = base_t * (0.95 ** (speed_lvl - 1))
        return max(base_t * 0.1, t)

    def get_auto_pump_flow(self, lvl=None):
        if lvl is None: lvl = self.pump.get("lvl_auto", 0)
        if lvl <= 0: return 0.0
        # Читаємо базова_потужність + (рівень * приріст)
        return GAME_CONFIG["pump_auto_base"] + ((lvl - 1) * GAME_CONFIG["pump_auto_add"])

    def get_water_cons(self, cid, count, speed_lvl):
        c_time = self.get_crop_time(cid, speed_lvl)
        w_mult = CROPS_DB.get(cid, {}).get("w_mult", 10)
        return ((count ** 0.5) / (c_time ** 0.8)) * w_mult

    def get_crop_price(self, cid):
        base_p = CROPS_DB.get(cid, {}).get("base_p", 5)
        p_step = CROPS_DB.get(cid, {}).get("p_step", 2)
        return base_p + (self.crop_prices.get(cid, 1) - 1) * p_step

    def get_upg_cost(self, cid, u_type, lvl):
        base = CROPS_DB.get(cid, {}).get(f"c_{u_type}", 50)
        if u_type == "p":
            cost = base * (lvl ** 1.5)
            penalty = 1.0 + GAME_CONFIG["price_penalty_mult"] * (lvl // GAME_CONFIG["price_penalty_lvl"])
            return int(cost * penalty)
        if u_type == "s": return int(base * (lvl ** 1.45))
        return int(base * (lvl ** 1.25))

    def get_multi_cost_info(self, cid, stat_type, mult):
        plot = self.gh[self.curr_loc]
        cd = plot["crops"][cid]
        base_t = CROPS_DB.get(cid, {}).get("time", 5.0)

        lvl = self.crop_prices.get(cid, 1) if stat_type == "price" else cd.get(stat_type, 1)
        u_str = "p" if stat_type == "price" else ("c" if stat_type == "count" else "s")

        actual_mult = 0;
        total_cost = 0
        for i in range(mult):
            if stat_type == "speed" and self.get_crop_time(cid, lvl + i) <= base_t * 0.1001: break
            c_cost = self.get_upg_cost(cid, u_str, lvl + i)
            if self.coins >= total_cost + c_cost:
                total_cost += c_cost
                actual_mult += 1
            else:
                break

        if actual_mult == 0: return self.get_upg_cost(cid, u_str, lvl), lvl, 0
        return total_cost, lvl + actual_mult, actual_mult

    def get_pump_cost_info(self, t, mult):
        lvl = self.pump.get(f"lvl_{t}", 1 if t != "auto" else 0)
        total_cost = 0;
        actual_mult = 0
        cfg = GAME_CONFIG
        for i in range(mult):
            if t == "man":
                cost = int(cfg["pump_man_cost_base"] * ((lvl + i) ** cfg["pump_man_cost_exp"]))
            elif t == "auto":
                cost = int(cfg["pump_auto_cost_base"] * ((lvl + i + 1) ** cfg["pump_auto_cost_exp"]))
            else:
                cost = int(cfg["pump_max_cost_base"] * ((lvl + i) ** cfg["pump_max_cost_exp"]))

            if self.coins >= total_cost + cost:
                total_cost += cost
                actual_mult += 1
            else:
                break

        if actual_mult == 0:
            if t == "man":
                return int(cfg["pump_man_cost_base"] * (lvl ** cfg["pump_man_cost_exp"])), lvl, 0
            elif t == "auto":
                return int(cfg["pump_auto_cost_base"] * ((lvl + 1) ** cfg["pump_auto_cost_exp"])), lvl, 0
            else:
                return int(cfg["pump_max_cost_base"] * (lvl ** cfg["pump_max_cost_exp"])), lvl, 0
        return total_cost, lvl + actual_mult, actual_mult

    def buy_pump_upg(self, t):
        cost, nxt_lvl, actual_mult = self.get_pump_cost_info(t, self.upg_mult)
        if actual_mult > 0 and self.coins >= cost:
            self.coins -= cost
            self.pump[f"lvl_{t}"] = nxt_lvl
            self.status_msg = f"Насос покращено (+{actual_mult})!"
            return True
        self.status_msg = "Мало $!"
        return False

    def upg_pump_max(self):
        upgraded = False
        while True:
            c_m, _, m_m = self.get_pump_cost_info("man", 1)
            c_a, _, m_a = self.get_pump_cost_info("auto", 1)
            c_x, _, m_x = self.get_pump_cost_info("max", 1)
            options = []
            if m_m > 0 and self.coins >= c_m: options.append(("man", c_m))
            if m_a > 0 and self.coins >= c_a: options.append(("auto", c_a))
            if m_x > 0 and self.coins >= c_x: options.append(("max", c_x))
            if not options: break
            best = min(options, key=lambda x: x[1])
            self.coins -= best[1]
            self.pump[f"lvl_{best[0]}"] += 1
            upgraded = True
        if upgraded:
            self.status_msg = "Насос покращено!"
            return True
        self.status_msg = "Мало $!"
        return False

    # ІДЕАЛЬНА ПРОГНОЗОВАНА ФОРМУЛА ДОБРИВ
    def get_fert_cost(self, plot_data):
        if not plot_data.get("crops"): return 0
        total_seedlings = sum(cdata.get("count", 1) for cdata in plot_data["crops"].values())
        return GAME_CONFIG["fert_base_cost"] + int(total_seedlings * GAME_CONFIG["fert_seed_cost"])

    def get_fert_all_cost(self):
        total_cost = sum(self.get_fert_cost(p) for p in self.gh.values() if p.get("crops"))
        if total_cost == 0: return 0
        return int(total_cost * GAME_CONFIG["fert_all_mult"])

    def fert_all(self):
        cost = self.get_fert_all_cost()
        if cost <= 0: return False
        if self.coins >= cost:
            self.coins -= cost
            count = 0
            for plot in self.gh.values():
                if plot.get("crops"):
                    for cdata in plot["crops"].values():
                        cdata["fert"] = 0
                        count += 1
            self.status_msg = f"Масове удобрення! Прискорено {count} культур."
            return True
        self.status_msg = "Мало $!"
        return False

    def plant_crop(self, cid):
        cost = CROPS_DB.get(cid, {}).get("seed_cost", 10)
        if self.coins >= cost:
            plot = self.gh[self.curr_loc]
            if cid in plot["crops"]:
                self.status_msg = "Ця культура вже росте!"
                return False
            self.coins -= cost
            plot["crops"][cid] = {"count": 1, "speed": 1, "tick": 0, "fert": 999}
            self.status_msg = f"Посаджено: {CROPS_DB[cid]['name']}"
            return True
        self.status_msg = "Мало $!"
        return False

    def manual_pump(self):
        pwr = 10 + (self.pump.get("lvl_man", 1) - 1) * GAME_CONFIG["pump_man_add"]
        mx = 500 + (self.pump.get("lvl_max", 1) - 1) * GAME_CONFIG["pump_max_add"]
        self.pump["acc"] = min(mx, self.pump.get("acc", 0) + pwr)

    def upg_crop_stat(self, cid, stat_type):
        cost, nxt_lvl, actual_mult = self.get_multi_cost_info(cid, stat_type, self.upg_mult)
        if actual_mult == 0:
            self.status_msg = "Ліміт / Мало $!"
            return False

        if self.coins >= cost:
            self.coins -= cost
            plot = self.gh[self.curr_loc]
            cd = plot["crops"][cid]
            if stat_type == "price":
                self.crop_prices[cid] = nxt_lvl
            else:
                cd[stat_type] = nxt_lvl
            self.status_msg = f"Покращено (+{actual_mult})!"
            self.check_unlocks()
            return True
        self.status_msg = "Мало $!"
        return False

    def upg_crop_max(self, cid):
        cd = self.gh[self.curr_loc]["crops"][cid]
        base_t = CROPS_DB.get(cid, {}).get("time", 5.0)
        upgraded = False
        while True:
            spd_lvl = cd.get('speed', 1);
            cnt_lvl = cd.get('count', 1)
            cost_c = self.get_upg_cost(cid, 'c', cnt_lvl)
            cost_s = self.get_upg_cost(cid, 's', spd_lvl)
            can_buy_s = self.coins >= cost_s and self.get_crop_time(cid, spd_lvl) > base_t * 0.1001
            can_buy_c = self.coins >= cost_c
            if not can_buy_c and not can_buy_s: break
            if can_buy_c and can_buy_s:
                if cost_c <= cost_s:
                    self.coins -= cost_c; cd['count'] += 1
                else:
                    self.coins -= cost_s; cd['speed'] += 1
            elif can_buy_c:
                self.coins -= cost_c; cd['count'] += 1
            elif can_buy_s:
                self.coins -= cost_s; cd['speed'] += 1
            upgraded = True
        if upgraded:
            self.check_unlocks()
            self.status_msg = f"Прокачано {CROPS_DB[cid]['name']}!"
            return True
        self.status_msg = "Мало $!"
        return False

    def upg_plot_max(self):
        upgraded = False
        while True:
            best_upg = None
            min_cost = float('inf')
            for cid, cd in self.gh[self.curr_loc]["crops"].items():
                spd_lvl = cd.get('speed', 1);
                cnt_lvl = cd.get('count', 1)
                cost_c = self.get_upg_cost(cid, 'c', cnt_lvl);
                cost_s = self.get_upg_cost(cid, 's', spd_lvl)
                if self.coins >= cost_c and cost_c < min_cost:
                    min_cost = cost_c;
                    best_upg = (cid, 'c')
                if self.coins >= cost_s and cost_s < min_cost:
                    if self.get_crop_time(cid, spd_lvl) > CROPS_DB.get(cid, {}).get("time", 5.0) * 0.1001:
                        min_cost = cost_s;
                        best_upg = (cid, 's')
            if best_upg is None: break
            self.coins -= min_cost
            cid, u_type = best_upg
            if u_type == 'c':
                self.gh[self.curr_loc]["crops"][cid]['count'] += 1
            else:
                self.gh[self.curr_loc]["crops"][cid]['speed'] += 1
            upgraded = True
        if upgraded:
            self.check_unlocks()
            self.status_msg = "Грядку прокачано!"
            return True
        self.status_msg = "Мало $!"
        return False

    def fert_plot(self):
        plot = self.gh[self.curr_loc]
        cost = self.get_fert_cost(plot)
        if self.coins >= cost:
            self.coins -= cost
            for cdata in plot["crops"].values(): cdata["fert"] = 0
            self.status_msg = "Удобрено!"
            return True
        self.status_msg = "Мало $!"
        return False

    def sell(self, cid, amount):
        cur_amt = self.inv.get(cid, 0)
        if amount == "all":
            sell_amt = cur_amt
        else:
            sell_amt = min(cur_amt, int(amount))
        if sell_amt > 0:
            pr = self.get_crop_price(cid) if cid in CROPS_DB else next(
                (b["price"] for b in BOSS_DB.values() if b["loot"] == cid), 50)
            self.inv[cid] -= sell_amt
            self.coins += (sell_amt * pr)
            self.status_msg = f"Продано на {sell_amt * pr} $"
            return True
        self.status_msg = "Склад порожній!"
        return False

    def sell_all_crops(self):
        total_earned = 0
        for cid in CROPS_DB.keys():
            amt = self.inv.get(cid, 0)
            if amt > 0:
                total_earned += amt * self.get_crop_price(cid)
                self.inv[cid] = 0
        if total_earned > 0:
            self.coins += total_earned
            self.status_msg = f"Урожай продано на {total_earned} $"
            return True
        self.status_msg = "Склад порожній!"
        return False

    def sell_all_loot(self):
        total_earned = 0
        for b in BOSS_DB.values():
            cid = b["loot"]
            amt = self.inv.get(cid, 0)
            if amt > 0:
                total_earned += amt * b["price"]
                self.inv[cid] = 0
        if total_earned > 0:
            self.coins += total_earned
            self.status_msg = f"Лут продано на {total_earned} $"
            return True
        self.status_msg = "Склад порожній!"
        return False

    def upg_farm(self, fid, req):
        lvl = self.farms[fid].get("lvl", 0)
        cost = (lvl ** 2) + (11 * lvl) + 10
        if self.inv.get(req, 0) >= cost:
            self.inv[req] -= cost
            self.farms[fid]["lvl"] = lvl + 1
            self.farms[fid]["time"] = max(0.1, self.farms[fid].get("time", 6.0) * 0.99)
            self.status_msg = "Ферму покращено!"
            return True
        self.status_msg = "Мало луту!"
        return False

    def start_boss(self, bid):
        if time.time() < self.boss_cd_until:
            rem = self.boss_cd_until - time.time()
            self.status_msg = f"КД: {rem:.1f}с"
            return False

        if not self.active_boss:
            self.active_boss = bid
            kills = self.boss_kills.get(bid, 0)
            base_hp = BOSS_DB[bid].get("hp", 100)
            self.boss_hp = int(base_hp * (1.0 + kills * GAME_CONFIG["boss_hp_growth"]))
            self.boss_started = False
            self.status_msg = f"Бос: {BOSS_DB[bid]['name']} (Рівень: {kills + 1})"
            return True
        return False

    def hit_boss(self):
        if self.active_boss and self.boss_started:
            self.boss_hp -= self.stats.get("dmg", 1)
            if self.boss_hp <= 0:
                b = BOSS_DB[self.active_boss]
                kills = self.boss_kills.get(self.active_boss, 0)
                loot_mult = 1.0 + (kills * GAME_CONFIG["boss_loot_growth"])
                drop_base = random.randint(b.get("min", 1), b.get("max", 2))
                drop = max(1, int(drop_base * loot_mult))

                self.inv[b["loot"]] = self.inv.get(b["loot"], 0) + drop
                self.boss_kills[self.active_boss] = kills + 1

                xp_gain = max(10, int(
                    b["hp"] * (1.0 + kills * GAME_CONFIG["boss_hp_growth"]) // GAME_CONFIG["xp_boss_divider"]))
                self.stats["xp"] += xp_gain
                while self.stats["xp"] >= self.get_req_xp():
                    self.stats["xp"] -= self.get_req_xp();
                    self.stats["lvl"] += 1

                self.active_boss = None
                self.boss_started = False
                self.boss_cd_until = time.time() + GAME_CONFIG["boss_cd"]

                unlocked_new = self.check_unlocks()
                msg = f"Перемога! Лут x{drop} (+{xp_gain} XP)."
                if unlocked_new: msg += f" ВІДКРИТО: {CROPS_DB[unlocked_new]['name']}!"
                self.status_msg = msg

    def heal_combat(self):
        if self.inv.get("heal_pot", 0) > 0:
            self.inv["heal_pot"] -= 1
            self.stats["hp"] = min(self.stats.get("max_hp", 100), self.stats.get("hp", 100) + 50)
            self.status_msg = "Відновлено 50 ХП!"
        else:
            self.status_msg = "Немає зілля!"

    def flee_boss(self):
        self.active_boss = None
        self.boss_started = False
        self.boss_cd_until = time.time() + GAME_CONFIG["boss_cd"]
        self.status_msg = "Ви втекли."

    def craft(self, rec, max_craft=False):
        possible = [self.inv.get(k, 0) // v for k, v in rec["req"].items() if v > 0]
        max_possible = min(possible) if possible else 0
        craft_count = max_possible if max_craft else 1
        if max_possible < 1 or craft_count < 1:
            self.status_msg = "Мало рес.!"
            return False
        for k, v in rec["req"].items(): self.inv[k] -= v * craft_count
        if rec.get("stat") == "heal":
            self.stats["hp"] = min(self.stats.get("max_hp", 100), self.stats.get("hp", 100) + rec["val"] * craft_count)
            self.status_msg = f"Відновлено ХП (+{rec['val'] * craft_count})"
        elif "stat" in rec:
            self.stats[rec["stat"]] = self.stats.get(rec["stat"], 0) + rec["val"] * craft_count
            if rec["stat"] == "max_hp": self.stats["hp"] = self.stats.get("hp", 100) + rec["val"] * craft_count
            self.status_msg = f"Успішний крафт x{craft_count}!"
        return True

    def buy_global(self, gid):
        if gid in self.bought_globals:
            self.status_msg = "Вже куплено!"
            return False

        g = next((x for x in GLOBAL_UPGRADES if x["id"] == gid), None)
        if g and self.coins >= g["cost"]:
            self.coins -= g["cost"]
            if g["type"] == "inc":
                self.passive_inc += g["val"]
            elif g["type"] == "wat":
                self.pump["auto_bonus"] += g["val"]
            elif g["type"] == "dmg":
                self.stats["dmg"] += g["val"]
            elif g["type"] == "mhp":
                self.stats["max_hp"] += g["val"]
                self.stats["hp"] += g["val"]
            elif g["type"] == "arm":
                self.stats["armor"] += g["val"]

            self.bought_globals.append(gid)
            self.status_msg = f"Активовано: {g['name']}!"
            return True
        self.status_msg = "Мало $!"
        return False

    def check_unlocks(self):
        newly_unlocked = None
        for cid, c_info in CROPS_DB.items():
            if cid not in self.unlocked_crops:
                parent_id = next((k for k, v in CROPS_DB.items() if v.get("nxt") == cid), None)
                if parent_id and parent_id in self.unlocked_crops:
                    req_count = CROPS_DB[parent_id].get('unl', 999)
                    max_c = max([p.get("crops", {}).get(parent_id, {}).get("count", 0) for p in self.gh.values()] + [0])
                    if max_c >= req_count:
                        req_b = c_info.get("req_boss")
                        if not req_b or self.boss_kills.get(req_b, 0) > 0:
                            self.unlocked_crops.append(cid)
                            newly_unlocked = cid
        return newly_unlocked

    def fast_forward(self, seconds):
        for _ in range(int(seconds)):
            self.tick()
        self.status_msg = f"Час прискорено на {seconds} сек."

    def tick(self):
        if self.save_slot is None: return
        self.coins += self.passive_inc
        self.check_unlocks()

        if not self.active_boss and self.stats["hp"] < self.stats["max_hp"]:
            self.stats["hp"] = min(self.stats["max_hp"], self.stats["hp"] + max(1, self.stats["max_hp"] // 100))

        if self.active_boss and self.boss_started:
            b = BOSS_DB[self.active_boss]
            dmg_taken = max(b.get("dps", 10) * 0.1, b.get("dps", 10) * (30 / (30 + self.stats.get("armor", 0))))
            self.stats["hp"] -= int(dmg_taken)
            if self.stats["hp"] <= 0:
                self.stats["hp"] = 1;
                self.active_boss = None;
                self.boss_started = False
                self.status_msg = "Поразка! Ви втекли з арени."

        for f_id, fdata in self.farms.items():
            if fdata.get("lvl", 0) > 0:
                fdata["tick"] += 1.0
                if fdata["tick"] >= fdata.get("time", 6.0):
                    times_proc = int(fdata["tick"] // fdata["time"])
                    self.inv[f_id] = self.inv.get(f_id, 0) + (fdata["lvl"] * times_proc)
                    fdata["tick"] %= fdata["time"]

        auto_flow = self.get_auto_pump_flow() + self.pump.get("auto_bonus", 0)
        mx_b = 500 + (self.pump.get("lvl_max", 1) - 1) * GAME_CONFIG["pump_max_add"]
        self.pump["acc"] = min(mx_b, self.pump.get("acc", 0) + auto_flow)

        for c_id, plot in self.gh.items():
            if plot.get("crops"):
                tot_cons = sum(
                    self.get_water_cons(c, cd.get("count", 1), cd.get("speed", 1)) for c, cd in plot["crops"].items())
                tot_buf = sum(
                    CROPS_DB.get(c, {}).get("buf", 300) * cd.get("count", 1) for c, cd in plot["crops"].items())
                avg_tgt = sum(CROPS_DB.get(c, {}).get("target_hum", 60) for c in plot["crops"]) / len(plot["crops"])

                if self.pump.get("acc", 0) > 0:
                    draw = min(tot_buf - plot.get("buf", 0), self.pump.get("acc", 0))
                    self.pump["acc"] -= draw;
                    plot["buf"] = plot.get("buf", 0) + draw

                plot["buf"] -= tot_cons
                if plot.get("buf", 0) >= 0:
                    cur_hum = plot.get("hum", 60.0)
                    plot["hum"] = min(avg_tgt, cur_hum + 1.0) if cur_hum < avg_tgt else max(avg_tgt, cur_hum - 1.0)
                else:
                    plot["buf"] = 0;
                    plot["hum"] -= max(CROPS_DB.get(c, {}).get("drop", 1.0) for c in plot["crops"])
                plot["hum"] = max(0, min(100, plot.get("hum", 60.0)))

                for cid, cdata in plot["crops"].items():
                    ctype = CROPS_DB.get(cid, {})
                    f_spd = 2 if cdata.get("fert", 999) < self.get_max_fert() else 1
                    cdata["tick"] = cdata.get("tick", 0) + (1.0 * f_spd)

                    diff = abs(plot.get("hum", 60.0) - avg_tgt)
                    c_time = self.get_crop_time(cid, cdata.get("speed", 1))

                    if cdata["tick"] >= c_time:
                        cdata["tick"] -= c_time;
                        cdata["fert"] = cdata.get("fert", 999) + 1
                        max_y = cdata.get("count", 1);
                        dev = ctype.get("dev", 10)
                        earned = max(1, int(max_y * (1.0 - (diff / dev)))) if diff < dev else 1
                        self.inv[cid] = self.inv.get(cid, 0) + earned
                        self.stats["xp"] += int(ctype.get("time", 5))
                        while self.stats["xp"] >= self.get_req_xp():
                            self.stats["xp"] -= self.get_req_xp();
                            self.stats["lvl"] += 1


if __name__ == "__main__":
    from ui import start_ui

    engine = GameEngine()
    start_ui(engine)