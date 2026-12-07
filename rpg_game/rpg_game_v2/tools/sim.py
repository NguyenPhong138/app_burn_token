"""Bot tự chơi để kiểm tra cân bằng (đội 1-3 người, dùng AI của nút Tự động).

  python tools/sim.py                 1 seed (7), in chi tiết từng màn cho mỗi class chính
  python tools/sim.py 7 11            các seed này
  python tools/sim.py --many 20       20 seed, chỉ in tổng kết
  python tools/sim.py --solo ...      không chiêu mộ đồng đội

Mỗi bước: Đi tiếp, chọn hướng (ưu tiên Dấu chân quái), giải sự kiện bằng phương án có tỉ lệ cao nhất.
"hunts" là số bước đi (gồm cả sự kiện, rương, nghỉ chân).

Thời gian chờ được tắt để chạy nhanh.
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as cfg  # noqa: E402

cfg.TIME_SCALE = 0
from game import core as E  # noqa: E402

PLAN = {"knight": ["def", "hp", "res", "atk"], "priestess": ["hp", "res", "def", "mp"],
        "archer": ["atk", "hp", "dex", "def"], "mage": ["atk", "hp", "res", "mp"]}
WANT = {"knight": ["priestess", "archer", "mage"], "priestess": ["knight", "archer", "mage"],
        "archer": ["priestess", "knight", "mage"]}
STARTERS = [k for k, c in cfg.CLASSES.items() if not c.get("unlock")]


def play(cls, seed, solo=False, limit=5000):
    E.dice.rng.seed(seed)
    s = E.new_game()
    E.exec_command(s, "bot")
    E.exec_command(s, cls)
    hunts = bosses = 0
    rep = []

    def manage_party():
        if solo:
            return
        for want in WANT[cls]:
            if len(s["party"]) >= E.party.slots(s):
                break
            if want not in s["party"] and E.class_unlocked(s, want):
                E.exec_command(s, f"party join {want}")
        if E.class_unlocked(s, "mage") and "mage" not in s["party"] and len(s["party"]) == 3:
            out_cls = [c for c in s["party"] if c not in (cls, "priestess")][-1]
            E.exec_command(s, f"party swap {out_cls} mage")

    def shop():
        changed = True
        while changed:
            changed = False
            opts = []
            for m in E.party_members(s):
                for r in E.town.gear_rows(s, m):
                    if r["state"] == "ok":
                        opts.append((r["cost"], m["cls"], r["slot"]))
            if opts:
                cost, c, sl = min(opts)
                if s["gold"] - cost >= 60:
                    E.exec_command(s, f"gear {c} {sl}")
                    changed = True
        while s["gold"] > 150 and s["inv"]["hp"] < 3 + 2 * len(s["party"]):
            E.exec_command(s, "buy hp")
        if len(s["party"]) > 1 and s["gold"] > 2500 and s["inv"].get("revive", 0) < 1:
            E.exec_command(s, "buy revive")

    def spend():
        for m in E.party_members(s):
            i = 0
            while m["points"] > 0:
                if m["points"] >= 2 and i % 3 == 2 and 1 in E.unlocked_skills(s, m) and m["skill_up"][1] < 10:
                    E.exec_command(s, f"upgrade {m['cls']} 2")
                else:
                    E.exec_command(s, f"add {m['cls']} {PLAN[m['cls']][i % 4]}")
                i += 1

    def finish():
        g = 0
        while s["battle"] and g < 2000:
            g += 1
            E.exec_command(s, E.ai.choose(s) if g < 150 else "esc")  # đánh mãi không chết (hồi máu > sát thương): bỏ chạy

    def fight(boss):
        if boss:
            E.exec_command(s, "boss")
            finish()
            return
        E.exec_command(s, "go")
        fork = s["fork"] or []
        pref = ["beast", "trail", "light"]
        n = min(range(len(fork)), key=lambda i: pref.index(fork[i])) + 1 if fork else 1
        E.exec_command(s, f"path {n}")
        finish()
        if s["event"]:
            opts = [r for r in E.explore.event_options(s) if not r["ko"]]
            best = max(opts, key=lambda r: r["chance"]) if opts else None
            E.exec_command(s, f"choose {best['cls']}" if best and best["chance"] >= 40 else "choose skip")
            finish()

    for d in range(len(cfg.DIFFICULTIES)):
        for a in range(len(cfg.AREAS)):
            E.exec_command(s, f"area {a + 1} {d + 1}")
            stage_hunts = boss_losses = 0
            deaths0 = s["deaths"]
            while True:
                manage_party()
                shop()
                spend()
                need = any(m["ko"] or m["hp"] < E.stats(s, m)["max_hp"] * 0.6 for m in E.party_members(s))
                if need and s["gold"] >= E.rest_cost(s):
                    E.exec_command(s, "rest")
                ready = stage_hunts >= 8 + 10 * boss_losses and not any(m["ko"] for m in E.party_members(s))
                if ready:
                    if s["gold"] > 300:
                        E.exec_command(s, "buy atk")
                    E.exec_command(s, "use atk")
                    E.exec_command(s, "rest")
                    d0 = s["deaths"]
                    fight(True)
                    bosses += 1
                    if s["deaths"] == d0:
                        break
                    boss_losses += 1
                    stage_hunts = 0
                    continue
                fight(False)
                hunts += 1
                stage_hunts += 1
                if hunts > limit:
                    rep.append(f"KẸT ở D{d + 1}A{a + 1} lv={[m['lv'] for m in E.party_members(s)]}")
                    return rep, {"stuck": True, "hunts": hunts, "deaths": s["deaths"]}
            lv = ",".join(f"{m['cls'][:3]}{m['lv']}" for m in E.party_members(s))
            rep.append(f"D{d + 1}A{a + 1}: hunts={stage_hunts:3d} bossLoss={boss_losses} chết={s['deaths'] - deaths0:3d} "
                       f"đội=[{lv}] vàng={s['gold']:5d} bậc={E.shop_tier_cap(s)}")
    lv = [m["lv"] for m in E.party_members(s)]
    rep.append(f"TỔNG hunts={hunts} boss={bosses} chết={s['deaths']} cấp={lv}")
    return rep, {"stuck": False, "hunts": hunts, "deaths": s["deaths"], "lv": min(lv), "lvmax": max(lv)}


def main(argv):
    solo = "--solo" in argv
    argv = [a for a in argv if a != "--solo"]
    if argv[:1] == ["--many"]:
        n = int(argv[1]) if len(argv) > 1 else 20
        for c in STARTERS:
            res = [play(c, seed, solo)[1] for seed in range(1, n + 1)]
            ok = [r for r in res if not r["stuck"]]
            line = f"{c:10s} kẹt {len(res) - len(ok)}/{n}"
            if ok:
                line += (f" · hunts trung vị {statistics.median(r['hunts'] for r in ok):.0f}"
                         f" · chết trung vị {statistics.median(r['deaths'] for r in ok):.0f} (max {max(r['deaths'] for r in ok)})"
                         f" · cấp cuối {min(r['lv'] for r in ok)}-{max(r['lvmax'] for r in ok)}")
            print(line, flush=True)
        return
    for seed in [int(a) for a in argv] or [7]:
        print(f"### seed {seed}")
        for c in STARTERS:
            print("==", c)
            print("\n".join(play(c, seed, solo)[0]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
