"""Bot tự chơi để kiểm tra cân bằng: python sim.py [seed]. Tắt timeout để chạy nhanh."""
import sys
import config as cfg
cfg.TIME_SCALE = 0
import engine as E

def play(cls, seed):
    E.rng.seed(seed)
    s = E.new_game()
    E.exec_command(s, "bot"); E.exec_command(s, cls)
    hunts = bosses = 0
    rep = []
    def buy_all():
        for t in range(1, E.shop_tier_cap(s) + 1):
            for sl in "wab":
                E.exec_command(s, f"buy {sl}{t}")
    plan = {"knight": ["def", "hp", "atk", "luck"], "priestess": ["hp", "atk", "def", "luck"], "archer": ["atk", "hp", "luck", "def"]}[cls]
    def spend():
        i = 0
        while s["points"] > 0:
            E.exec_command(s, f"add {plan[i % len(plan)]}"); i += 1
    def fight(boss):
        E.exec_command(s, "boss" if boss else "hunt")
        g = 0
        while s["battle"] and g < 400:
            g += 1
            st = E.stats(s)
            if s["hp"] < st["max_hp"] * 0.35 and s["inv"]["hp"] > 0:
                E.exec_command(s, "item hp"); continue
            if cls == "priestess" and s["hp"] < st["max_hp"] * 0.5 and s["mp"] >= 20:
                E.exec_command(s, "skill"); continue
            if boss and cls == "knight" and "def" not in s["battle"]["buffs"] and s["mp"] >= 10:
                E.exec_command(s, "skill"); continue
            if boss and cls == "archer" and "atk" not in s["battle"]["buffs"] and s["mp"] >= 12:
                E.exec_command(s, "skill"); continue
            if boss and 1 in E.unlocked_skills(s) and s["mp"] >= E.CLASSES[cls]["skills"][1]["cost"]:
                E.exec_command(s, "skill 2"); continue
            E.exec_command(s, "atk")
    order = [(d, a) for d in range(3) for a in range(3)]
    for d, a in order:
        E.exec_command(s, f"area {a+1} {d+1}")
        stage_hunts = 0; boss_losses = 0
        while True:
            buy_all(); spend()
            st = E.stats(s)
            if s["hp"] < st["max_hp"] * 0.6:
                if s["gold"] >= E.rest_cost(s): E.exec_command(s, "rest")
                elif s["inv"]["hp"]: E.exec_command(s, "use hp")
            while s["gold"] > 150 and s["inv"]["hp"] < 5: E.exec_command(s, "buy hp")
            ready = stage_hunts >= 8 + 10 * boss_losses and s["hp"] >= st["max_hp"] * 0.85
            if ready:
                if s["gold"] > 300: E.exec_command(s, "buy atk")
                E.exec_command(s, "use atk")
                d0 = s["deaths"]; fight(True); bosses += 1
                if s["deaths"] == d0:
                    break
                boss_losses += 1
                stage_hunts = 0
                continue
            fight(False); hunts += 1; stage_hunts += 1
            if hunts > 6000: rep.append("STUCK"); return rep
        rep.append(f"D{d+1}A{a+1}: hunts={stage_hunts:3d} bossLoss={boss_losses} lv={s['lv']:2d} gold={s['gold']:5d} tier={E.shop_tier_cap(s)} gear={s['gear']}")
    rep.append(f"TOTAL hunts={hunts} bosses={bosses} deaths={s['deaths']} lv={s['lv']}")
    return rep

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    for c in cfg.CLASSES:
        print("==", c); print("\n".join(play(c, seed)))
