"""Kiểm thử luật chơi: python tests/test_engine.py"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as cfg  # noqa: E402
from game import core as E  # noqa: E402
from game.core import combat, dice  # noqa: E402

t = [1000.0]
dice.clock = lambda: t[0]
orig_chance = dice.chance


def later(sec=10**7):
    t[0] += sec


def fresh(cls="knight"):
    s = E.new_game()
    E.exec_command(s, "Aria")
    E.exec_command(s, cls)
    E.events.drain()
    return s


def main(s):
    return E.main_member(s)


def team(s, *others, lv=10):
    """Mở đủ ô và cho thêm đồng đội."""
    s["boss_clear"][0] = s["boss_clear"][1] = s["boss_clear"][2] = True
    main(s)["lv"] = lv
    for c in others:
        assert E.exec_command(s, f"party join {c}"), c
    return s


def one_enemy(s, boss=False, **kw):
    """Bắt đầu trận với đúng 1 quái, chỉnh chỉ số theo kw (đặt trước khi quái kịp đánh nếu nó đi trước thì cũng không sao)."""
    later()
    w = cfg.ENEMY_COUNT_WEIGHTS
    cfg.ENEMY_COUNT_WEIGHTS = {k: [100, 0, 0] for k in w}
    E.exec_command(s, "boss" if boss else "hunt")
    cfg.ENEMY_COUNT_WEIGHTS = w
    b = s["battle"]
    if b:
        b["enemies"][0].update(kw)
    return b


def finish(s, god=True):
    n = 0
    while s["battle"] and n < 500:
        if god:
            for e in s["battle"]["enemies"]:
                e["hp"] = min(e["hp"], 1)
        E.exec_command(s, "atk")
        n += 1


def until_turn(s, cls):
    n = 0
    while s["battle"] and E.combat.current_hero(s) != cls and n < 50:
        E.exec_command(s, "atk")
        n += 1


# 1. tạo nhân vật: chỉ class khởi đầu, chưa có Pháp sư
s = fresh("archer")
assert s["main"] == "archer" and s["party"] == ["archer"] and main(s)["name"] == "Aria"
assert main(s)["hp"] == cfg.CLASSES["archer"]["hp"]
s2 = E.new_game()
E.exec_command(s2, "X")
assert "Chưa có class" in E.exec_command(s2, "mage")[0]

# 2. công thức sát thương
assert combat.damage(2000, "phys", {"def": 500}) == 1500
assert combat.damage(2000, "arts", {"res": 30}) == 1400
assert combat.damage(100, "phys", {"def": 999}) == 5
assert combat.damage(100, "arts", {"def": 999, "res": 0}) == 100
assert combat.damage(100, "phys", {"def": 0, "traits": ["phys_immune"]}) == 0
assert combat.damage(100, "arts", {"res": 30, "traits": ["phys_immune"]}) == 70

# 3. đội hình: đủ 3 ô từ đầu, chiêu mộ cấp thấp hơn 2, đổi đội có thời gian chờ
s = fresh("knight")
assert E.party.slots(s) == 3
main(s)["lv"] = 9
main(s)["gear"]["w"] = 3
E.exec_command(s, "party join priestess")
p = E.member(s, "priestess")
assert s["party"] == ["knight", "priestess"] and p["lv"] == 7 and p["gear"]["w"] == 2 and p["name"] != "Aria"
assert "chưa mở khóa" in E.exec_command(s, "party join mage")[0]
E.exec_command(s, "party join archer")
assert len(s["party"]) == 3 and E.party.swap_remaining(s) == 0           # cho vào ô trống: không bị khóa
assert "không rời đội" in E.exec_command(s, "party leave knight")[0]
E.exec_command(s, "party leave archer")
assert s["party"] == ["knight", "priestess"] and E.party.swap_remaining(s) == cfg.PARTY_SWAP_SECONDS
assert "mới đổi tiếp" in E.exec_command(s, "party swap priestess archer")[0]
later(cfg.PARTY_SWAP_SECONDS)
E.member(s, "archer")["lv"] = 33
E.exec_command(s, "party swap priestess archer")
assert s["party"] == ["knight", "archer"] and E.member(s, "archer")["lv"] == 33   # giữ cấp khi quay lại
assert "priestess" in s["roster"] and not E.class_unlocked(s, "mage")
s["boss_clear"][2] = True
assert E.class_unlocked(s, "mage")

# 4. nhiều quái, thứ tự theo DEX, chọn mục tiêu
s = team(fresh("knight"), "priestess", "archer")
later()
cfg_w = cfg.ENEMY_COUNT_WEIGHTS
cfg.ENEMY_COUNT_WEIGHTS = {k: [0, 0, 100] for k in cfg_w}
E.exec_command(s, "hunt")
cfg.ENEMY_COUNT_WEIGHTS = cfg_w
b = s["battle"]
assert len(b["enemies"]) == 3
dexes = [E.stats(s, E.member(s, w))["dex"] if k == "hero" else E.enemy_stats(b["enemies"][w])["dex"] for k, w in b["order"]]
assert dexes == sorted(dexes, reverse=True)
assert E.combat.current_hero(s) in s["party"]
for e in b["enemies"]:
    e.update(hp=10**6, max_hp=10**6, atk=1, dex=0)
dice.chance = lambda p: False
E.exec_command(s, "atk 2")
assert b["enemies"][2]["hp"] < 10**6 and b["target"] == 2
dice.chance = orig_chance

# 5. khiêu khích: quái chỉ đánh hiệp sĩ, khiên ảo đỡ trước
s = team(fresh("knight"), "priestess", "archer")
b = one_enemy(s, atk=60, dex=0, hp=10**6, max_hp=10**6)
for m in E.party_members(s):
    m["hp"] = E.stats(s, m)["max_hp"]
dice.chance = lambda p: False
until_turn(s, "knight")
k = main(s)
E.exec_command(s, "skill 1 0")
assert b["enemies"][0]["taunt"]["by"] == "knight" and "res" in E.stats(s, k)["buffed"] and b["shield"]["knight"] > 0
hp_others = [m["hp"] for m in E.party_members(s) if m["cls"] != "knight"]
for _ in range(4):
    if s["battle"] and b["enemies"][0]["taunt"]:
        E.exec_command(s, "atk")
assert [m["hp"] for m in E.party_members(s) if m["cls"] != "knight"] == hp_others
dice.chance = orig_chance

# 6. boss: lấy đà rồi đòn diện rộng trúng cả đội; còn 30% thì dồn lực
s = team(fresh("knight"), "priestess", "archer", lv=30)
for m in E.party_members(s):
    m["lv"] = 30
    E.full_heal(s, m)
b = one_enemy(s, boss=True, atk=40, dex=0, hp=10**6, max_hp=10**6)
dice.chance = lambda p: False
E.events.drain()
for _ in range(cfg.BOSS_AOE_EVERY * 3 + 2):
    if s["battle"]:
        E.exec_command(s, "atk")
evs = E.events.drain()
kinds = [e["kind"] for e in evs]
assert "charge" in kinds and "aoe" in kinds and kinds.index("charge") < kinds.index("aoe")
assert len([e for e in evs if e["kind"] == "aoe"][0]["hits"]) == 3
boss = b["enemies"][0]
boss["hp"] = int(boss["max_hp"] * 0.2)
for _ in range(4):
    if s["battle"]:
        E.exec_command(s, "atk")
assert boss["desperate_done"]
dice.chance = orig_chance

# 7. gục tới hết trận, cuộn hồi sinh dùng trong trận, nhà nghỉ cho đứng dậy
s = team(fresh("knight"), "priestess", lv=20)
b = one_enemy(s, atk=1, dex=0, hp=10**6, max_hp=10**6)
pr = E.member(s, "priestess")
combat._knock_out(s, pr, [])
assert pr["ko"]
s["inv"]["revive"] = 1
until_turn(s, "knight")
E.exec_command(s, "item revive")
assert not pr["ko"] and pr["hp"] == math.floor(E.stats(s, pr)["max_hp"] * cfg.REVIVE_HP) and s["inv"]["revive"] == 0
combat._knock_out(s, pr, [])
finish(s)
assert pr["ko"] and s["battle"] is None                 # vẫn gục sau trận
assert "chỉ dùng trong trận" in E.exec_command(s, "use revive")[0]
s["gold"] = 10**5
E.exec_command(s, "rest")
assert not pr["ko"] and pr["hp"] == E.stats(s, pr)["max_hp"]

# 8. cả đội gục: mất vàng, khóa, mọi người dậy với 30%
s = team(fresh("knight"), "priestess", lv=5)
s["gold"] = 1000
b = one_enemy(s, atk=10**5, dex=0, hp=10**6, max_hp=10**6)
dice.chance = lambda p: False
while s["battle"]:
    E.exec_command(s, "atk")
dice.chance = orig_chance
assert s["gold"] == 900 and s["lock_reason"] == "death" and E.lock_remaining(s) == cfg.DEATH_LOCK_SECONDS
assert all(not m["ko"] and m["hp"] > 0 for m in E.party_members(s))
assert "lửa trại" in E.exec_command(s, "hunt")[0]

# 9. chia EXP theo số người; độ khó 3 có EXP x1.5 thêm
s = team(fresh("knight"), "priestess", lv=1)
for m in E.party_members(s):
    m["lv"], m["exp"] = 1, 0
b = one_enemy(s, exp=100, gold=0)
finish(s)
assert all(m["exp"] == 50 or m["lv"] > 1 for m in E.party_members(s))
tmpl = cfg.AREAS[0]["monsters"][0]
assert combat.make_enemy(0, 2, False, tmpl)["exp"] == round(tmpl["exp"] * cfg.DIFFICULTIES[2]["exp"])
assert cfg.DIFFICULTIES[2]["exp"] >= cfg.DIFFICULTIES[2]["reward"] * 1.5

# 10. thanh mệt: mỗi trận +1 phút, đủ 5 trận liền thì nghỉ; chơi chậm thì không bị chặn
s = fresh("knight")
t[0] = 5 * 10**8
for i in range(cfg.FIGHTS_PER_BREAK):
    assert E.lock_remaining(s) == 0, i
    one_enemy(s)
    t[0] -= 10**7          # one_enemy tua giờ; trả lại để các trận liền nhau
    finish(s)
    assert E.fatigue_count(s) == i + 1, (i, E.fatigue_count(s))
assert E.lock_remaining(s) == cfg.FIGHTS_PER_BREAK * cfg.FATIGUE_PER_FIGHT
t[0] += 61
assert E.fatigue_count(s) == 4 and E.lock_remaining(s) > 0
t[0] += cfg.FIGHTS_PER_BREAK * 60
assert E.fatigue_count(s) == 0 and E.lock_remaining(s) == 0
s = fresh("knight")
main(s)["lv"] = 30
for i in range(12):          # mỗi trận cách nhau 2 phút: không bao giờ bị khóa
    t[0] += 120
    E.exec_command(s, "hunt")
    assert s["battle"], i
    finish(s)

# 11. nâng cấp trang bị theo thành viên, giày hiệp sĩ khác người khác
s = team(fresh("knight"), "archer")
s["gold"] = 10**5
kn, ar = main(s), E.member(s, "archer")
kn["gear"] = {"w": 0, "a": 0, "b": 0}
s["unlocked_area"] = 2
E.exec_command(s, "gear knight w")
g0 = s["gold"]
E.exec_command(s, "gear knight w")
assert kn["gear"]["w"] == 2 and g0 - s["gold"] == 220 - math.floor(50 * 0.75)
assert E.gear_item("knight", "b", 1)["name"] != E.gear_item("archer", "b", 1)["name"]
assert "dex" not in E.gear_item("knight", "b", 1)["stats"] and "dex" in E.gear_item("archer", "b", 1)["stats"]
assert len(E.town.gear_rows(s, ar)) == 3
s["unlocked_area"], s["best_diff"] = 0, 0
kn["gear"]["w"] = E.shop_tier_cap(s)
assert "chưa mở" in E.exec_command(s, "gear knight w")[0]
assert "chỉ bán vật phẩm" in E.exec_command(s, "buy w1")[0]
E.exec_command(s, "buy revive")
assert s["inv"]["revive"] == 1

# 12. Pháp sư: băng giảm DEX, dây leo giảm DEF và RES; đánh thường là phép
s = team(fresh("knight"), "mage")
mg = E.member(s, "mage")
mg["lv"], mg["mp"] = 20, 999
b = one_enemy(s, hp=10**6, max_hp=10**6, atk=1, dex=500, res=40)
b["enemies"][0]["def"] = 50
dice.chance = lambda p: False
until_turn(s, "mage")
e = b["enemies"][0]
E.exec_command(s, "skill 2 0")
assert e["debuffs"]["dex"]["mul"] < 1 and E.enemy_stats(e)["dex"] < 500
until_turn(s, "mage")
r0, d0 = E.enemy_stats(e)["res"], E.enemy_stats(e)["def"]
E.exec_command(s, "skill 3 0")
assert E.enemy_stats(e)["res"] < r0 and E.enemy_stats(e)["def"] < d0
assert E.stats(s, mg)["atk_type"] == "arts" and E.stats(s, E.member(s, "knight"))["atk_type"] == "phys"
dice.chance = orig_chance

# 13. Tư tế: hồi máu theo lượt cho cả đội
s = team(fresh("priestess"), "knight", lv=20)
pr = main(s)
pr["mp"] = 999
b = one_enemy(s, hp=10**6, max_hp=10**6, atk=1, dex=0)
dice.chance = lambda p: False
kn = E.member(s, "knight")
kn["hp"] = 10
until_turn(s, "priestess")
E.exec_command(s, "skill 2")
assert set(b["hot"]) <= {"priestess", "knight"} and len(b["hot"]) >= 1
until_turn(s, "priestess")
assert kn["hp"] > 10 + 1                       # đầu lượt hiệp sĩ được hồi (quái chỉ gây 1 sát thương)
dice.chance = orig_chance

# 14. Linh hồn: miễn vật lý, tự tan biến; trận chỉ có nó thì không thưởng
s = fresh("knight")
spirit = [m for m in cfg.AREAS[3]["monsters"] if "phys_immune" in m.get("traits", [])][0]
s["unlocked_area"] = 3
E.exec_command(s, "area 4")
b = one_enemy(s)
b["enemies"][0] = combat.make_enemy(3, 0, False, spirit)
b["enemies"][0].update(atk=1, dex=0)
combat._new_round(s)
combat.advance(s, [])
g0 = s["gold"]
dice.chance = lambda p: False
for _ in range(cfg.FLEETING_TURNS + 3):
    if s["battle"]:
        E.exec_command(s, "atk")
dice.chance = orig_chance
assert s["battle"] is None and s["gold"] == g0

# 15. trốn thoát = DEX trung bình của đội, boss giảm nửa
s = team(fresh("knight"), "archer")
one_enemy(s, dex=0)
dex = [E.stats(s, m)["dex"] for m in E.party_members(s)]
assert E.combat.flee_chance(s) == round(max(cfg.FLEE_MIN, min(cfg.FLEE_MAX, sum(dex) / 2)))

# 16. Tự động đánh mở theo khu khi hạ boss
s = fresh("archer")
one_enemy(s, dex=0)
assert "mở khi hạ boss" in E.exec_command(s, "auto")[0]
s["battle"] = None
s["boss_clear"][0] = True
one_enemy(s, dex=0, hp=5, max_hp=5)
n = 0
while s["battle"] and n < 50:
    E.exec_command(s, "auto")
    n += 1
assert s["battle"] is None

# 17. boss mở khu, ô đội hình, Pháp sư; có 4 khu
s = fresh("knight")
main(s)["lv"] = 60
E.full_heal(s, main(s))
for a in range(len(cfg.AREAS)):
    assert "Cả đội đến" in E.exec_command(s, f"area {a + 1} 1")[0], a
    one_enemy(s, boss=True, dex=0, atk=1)
    finish(s)
assert len(cfg.AREAS) == 4 and all(s["boss_clear"]) and s["cleared"] and E.party.slots(s) == 3
assert E.class_unlocked(s, "mage")

# 18. lưu/nạp: v5 khứ hồi, save bản 2 (v4, một nhân vật) thành đội 1 người
s = team(fresh("knight"), "priestess")
one_enemy(s)
assert E.migrate(json.loads(json.dumps(s))) == s
v4 = {"v": 4, "setup": None, "name": "Cũ", "cls": "archer", "lv": 9, "exp": 3, "hp": 50, "mp": 10, "gold": 777, "points": 2,
      "alloc": {"atk": 1, "def": 0, "res": 0, "dex": 0, "luck": 0, "hp": 0, "mp": 0}, "skill_up": [1, 0, 0],
      "area": 2, "diff": 0, "unlocked_area": 2, "diff_unlocked": [2, 2, 1], "best_diff": 1,
      "gear": {"w": 2, "a": 1, "b": 0}, "inv": {"hp": 4, "mp": 1, "atk": 0, "def": 0}, "pot_buff": {"atk": 0, "def": 0},
      "battle": {"enemy": {}}, "fights": 2, "locked_until": 0, "lock_reason": "", "cleared": False, "kills": 5, "deaths": 1}
m = E.migrate(v4)
assert m["v"] == 5 and m["main"] == "archer" and m["party"] == ["archer"] and m["roster"]["archer"]["lv"] == 9
assert m["roster"]["archer"]["gear"]["w"] == 2 and m["gold"] == 777 and m["battle"] is None
assert m["boss_clear"] == [True, True, False, False] and len(m["diff_unlocked"]) == 4 and m["inv"]["revive"] == 0
v4["cleared"] = True
assert E.migrate(v4)["unlocked_area"] == 3 and E.class_unlocked(E.migrate(v4), "mage")
assert E.migrate({"v": 1}) is None and E.migrate("x") is None

# 19. mọi quái và class đều có hình (ảnh PNG trong assets/, hoặc hình lưới dự phòng)
from ui.scene import sprites as SP  # noqa: E402
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
has = lambda name: os.path.exists(os.path.join(ASSETS, name + ".png"))  # noqa: E731
for a in cfg.AREAS:
    for mon in a["monsters"] + [a["boss"]]:
        sp = mon["sprite"]
        assert has(f"mon/{sp}") or has(f"boss/{sp}_left") or sp in SP.MONSTER_ART or sp in SP.HUMANOIDS, mon["name"]
import json  # noqa: E402
frames = json.load(open(os.path.join(ASSETS, "hero", "frames.json"), encoding="utf-8"))
for c in cfg.CLASSES:
    for f in ("down", "up", "left", "right"):
        n = frames[c][f]
        assert n >= 1, (c, f)
        for i in range(n):
            assert has(f"hero/{c}_{f}_{i}"), (c, f, i)
    for move in ("attack", "skill"):
        assert frames[c].get(move) == 3, (c, move)
        for i in range(3):
            assert has(f"hero/{c}_{move}_{i}"), (c, move, i)
for pose in ("left", "attack", "charge", "ultimate", "appear"):
    assert has(f"boss/witch_{pose}"), pose
for name in ("lizard", "skeleton"):
    assert has(f"mon/{name}") and has(f"mon/{name}_attack"), name
for name in ("goblin", "goblin_king", "orc", "orc_chief", "zombie", "mummy", "dark_knight"):
    for pose in ("attack", "charge", "ultimate"):
        assert has(f"mon/{name}_{pose}"), (name, pose)
for kind, ts in SP.TILESETS.items():
    for d in ts["deco"] + [ts["border"]]:
        assert has(f"deco/{d}") or d in SP.DECO_ART, (kind, d)
    for tile in ("ground", "edge_top", "path", "edge_bot"):
        g = SP.tile_grid(kind, tile, 3, 4)
        assert len(g) == 16 and all(len(r) == 16 and all(r) for r in g), (kind, tile)

# 20. Đi tiếp: ngã ba 3 hướng, bảng D20, phục kích, rương, nghỉ chân
X = E.explore
orig_d20 = X.d20
dice.chance = orig_chance
s = team(fresh("knight"), "priestess", "archer")
later()
assert "ngã ba" in E.exec_command(s, "go")[0] and len(s["fork"]) == 3 and len(set(s["fork"])) > 1
assert "chọn hướng" in E.exec_command(s, "go")[0]                      # đang ở ngã ba thì không mở ngã ba mới
s["fork"] = ["beast", "trail", "light"]
X.d20 = lambda: 5
E.exec_command(s, "path 1")
assert s["battle"] and s["fork"] is None and not s["battle"]["opening"]
finish(s)
later()
E.exec_command(s, "go"); s["fork"] = ["beast", "trail", "light"]
X.d20 = lambda: 1
E.exec_command(s, "path 2")
b = s["battle"]
assert b["opening"] == "ambush" and b["order"][0][0] == "enemy"         # phục kích: quái đi trước vòng đầu
finish(s)
later()
g0, inv0 = s["gold"], sum(s["inv"].values())
E.exec_command(s, "go"); s["fork"] = ["beast", "trail", "light"]
X.d20 = lambda: 19
out = E.exec_command(s, "path 1")
assert not s["battle"] and s["gold"] == g0 + X.gold_unit(s) * cfg.LOOT_GOLD and sum(s["inv"].values()) == inv0 + 1, out
for m in E.party_members(s):
    m["hp"] = 1
E.exec_command(s, "go"); s["fork"] = ["beast", "trail", "light"]
X.d20 = lambda: 20
E.exec_command(s, "path 3")
assert all(m["hp"] > 1 for m in E.party_members(s))                      # nghỉ chân
assert X._outcome(s, "light", 10) == "event" and X._outcome(s, "beast", 10) == "fight"
s["journey"]["alarm"] = 2
assert X._outcome(s, "light", 3) == "ambush" and X._outcome(s, "light", 4) == "fight"

# 21. sự kiện: 2 loại mỗi khu mỗi hành trình, lặp lại được, làm mới ở nhà nghỉ
s = team(fresh("knight"), "priestess", "archer")
later()
seen = set()
X.d20 = lambda: 16
for _ in range(25):
    E.exec_command(s, "go"); s["fork"] = ["light", "light", "trail"]
    E.exec_command(s, "path 1")
    assert s["event"], "phải gặp sự kiện"
    seen.add(s["event"]["id"])
    assert "quyết định" in E.exec_command(s, "go")[0]                  # sự kiện đang chờ chặn Đi tiếp
    E.exec_command(s, "choose skip")
    later()
assert len(seen) == cfg.EVENTS_PER_JOURNEY and all(cfg.EVENTS[i]["area"] == 0 for i in seen)
assert set(s["journey"]["events"]["0"]) == seen
s["gold"] = 10**5
E.exec_command(s, "rest")
assert s["journey"]["events"] == {}
for a in range(len(cfg.AREAS)):
    evs = [e for e in cfg.EVENTS.values() if e["area"] == a]
    assert len(evs) == 6, a
    for e in evs:
        assert set(e["options"]) == {"knight", "priestess", "archer", "mage"}, e["title"]
        for o in e["options"].values():
            for f in o["ok_fx"] + o["fail_fx"]:
                X.fx_text([f])                                          # mọi hiệu ứng đều đọc được

# 22. giải sự kiện: D20 + điểm cộng so với DC, tung 20/1, hiệu ứng, phương án chỉ của người trong đội
s = team(fresh("knight"), "archer")
later()
s["event"] = {"id": "mist_path"}
opts = X.event_options(s)
assert [r["cls"] for r in opts] == ["knight", "archer"]
assert X.success_chance(5, 15) == 55 and X.success_chance(0, 30) == 5 and X.success_chance(30, 2) == 95
assert "không có người" in E.exec_command(s, "choose mage")[0]
X.d20 = lambda: 7                                                       # 7 + 5 = 12 >= DC 12: thành công
E.exec_command(s, "choose archer")
assert s["event"] is None and s["journey"]["opening"] == "first"
s["event"] = {"id": "mist_path"}
X.d20 = lambda: 6                                                       # 6 + 5 = 11 < 12: thất bại -> phục kích ngay
E.exec_command(s, "choose archer")
assert s["battle"] and s["battle"]["opening"] == "ambush"
finish(s)
later()
s["event"] = {"id": "mist_path"}
X.d20 = lambda: 20                                                      # tung 20: luôn thành công (+2 dù DC 15)
g0 = s["gold"]
E.exec_command(s, "choose knight")
assert s["gold"] == g0 + X.gold_unit(s) * cfg.NAT20_GOLD
s["event"] = {"id": "stone_ranger"}
X.d20 = lambda: 1                                                       # tung 1: luôn thất bại, mất thêm HP
k = main(s)
k["hp"] = E.stats(s, k)["max_hp"]
E.exec_command(s, "choose knight")
assert k["hp"] < E.stats(s, k)["max_hp"]
# thưởng/phạt lần kiểm tra kế, lợi thế
X.apply_effects(s, "knight", ["check:2", "dis"], [])
s["event"] = {"id": "mist_path"}
assert X.event_options(s)[0]["extra"] == 2
X.d20 = lambda: 10
E.exec_command(s, "choose knight")                                      # 10 + 2 + 2 = 14 < 15
assert s["journey"]["check"] == 0 and s["journey"]["adv"] == 0
# hiệu ứng chờ trận kế tiếp: buff, debuff, độc nhẹ, cure
X.apply_effects(s, "knight", ["buff:def:1.2:self", "debuff:atk:0.8:party:Sợ hãi", "poison:party", "cure"], [])
assert [x["kind"] for x in s["journey"]["next"]] == ["buff"]
X.apply_effects(s, "knight", ["debuff:atk:0.5:self:Sợ hãi", "poison:self", "first"], [])
d0 = E.stats(s, k)["def"]
a0 = E.stats(s, k)["atk"]
k["hp"] = E.stats(s, k)["max_hp"]
b = one_enemy(s, hp=10**6, max_hp=10**6, atk=1)
assert b["opening"] == "first" and all(kind == "hero" for kind, _ in b["order"])   # quái mất vòng đầu
assert E.stats(s, k)["def"] > d0 and E.stats(s, k)["atk"] < a0 and "knight" in b["poison"]
assert s["journey"]["next"] == [] and s["journey"]["opening"] is None
finish(s)
# hiệu ứng mất máu ngoài trận không làm gục; mất mana; vàng; vật phẩm; báo động; thời gian
k["hp"] = 3
X.apply_effects(s, "knight", ["hp:-90:self", "mp:-50:self", "item:mp:2", "alarm:5", "lose:hp"], [])
assert k["hp"] == 1 and s["journey"]["alarm"] == cfg.ALARM_MAX
f0 = s["fatigue_until"] = dice.clock() + 100
X.apply_effects(s, "knight", ["time:-60"], [])
assert abs(s["fatigue_until"] - (f0 - 60)) < 1e-6
# báo động làm tăng số quái
w = cfg.ENEMY_COUNT_WEIGHTS
cfg.ENEMY_COUNT_WEIGHTS = {k_: [100, 0, 0] for k_ in w}
assert E.combat.enemy_count(2, 0) == 1 and E.combat.enemy_count(2, 3) in (1, 3)
cfg.ENEMY_COUNT_WEIGHTS = w
# cả đội gục: hành trình kết thúc
s["journey"]["alarm"] = 2
b = one_enemy(s, atk=10**6, dex=999, hp=10**6, max_hp=10**6)
finish(s, god=False)
assert s["journey"]["alarm"] == 0
X.d20 = orig_d20

# 23. quái tung hiệu ứng xấu (Sợ hãi, Ám ảnh, Choáng váng)
s = fresh("knight")
later()
b = one_enemy(s, hp=10**6, max_hp=10**6, atk=5, dex=999, traits=["fear", "haunt"])
dice.chance = lambda p: False
k = main(s)
a0 = E.stats(s, k)["atk"]
if E.combat.current_hero(s) is None or not b["buffs"].get("knight"):
    E.exec_command(s, "atk")
assert "mon_fear" in b["buffs"]["knight"] and "mon_haunt" in b["buffs"]["knight"]
assert "atk" in E.stats(s, k)["debuffed"]
dice.chance = orig_chance
finish(s)

print("ENGINE OK")
