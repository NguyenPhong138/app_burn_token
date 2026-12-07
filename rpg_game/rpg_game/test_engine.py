"""Kiểm thử nhanh logic: python test_engine.py"""
import json, math
import config as cfg
import engine as E

t = [1000.0]
E.clock = lambda: t[0]

def fresh(cls="knight"):
    s = E.new_game(); E.exec_command(s, "Aria"); E.exec_command(s, cls); return s

def fight_to_end(s, boss=False, god=False):
    E.exec_command(s, "boss" if boss else "hunt")
    n = 0
    while s["battle"] and n < 500:
        if god: s["battle"]["enemy"]["hp"] = 1; s["hp"] = E.stats(s)["max_hp"]
        E.exec_command(s, "atk"); n += 1

# 1. tạo nhân vật + chỉ số lớp
for c, hp in (("knight", 150), ("priestess", 120), ("archer", 100)):
    s = fresh(c); assert s["hp"] == hp and E.stats(s)["max_hp"] == hp
assert E.CLASSES["priestess"]["hp"] > E.CLASSES["archer"]["hp"]

# 2. độ khó nhân chỉ số quái
e1, e3 = E.make_enemy(2, 0, True), E.make_enemy(2, 2, True)
assert (e1["hp"], e1["atk"], e1["def"]) == (800, 50, 24) and (e3["hp"], e3["atk"], e3["def"]) == (1600, 75, 36), (e1, e3)
assert e3["exp"] == round(330 * 2.5)

# 3. area: khóa/mở
s = fresh()
assert "chưa mở" in E.exec_command(s, "area 2")[0]
assert "chưa mở" in E.exec_command(s, "area 1 2")[0]
assert E.exec_command(s, "area")[0].startswith("Bạn đang ở")
s["unlocked_area"] = 1; s["diff_unlocked"][1] = 2
out = E.exec_command(s, "rpg area 2 2"); assert (s["area"], s["diff"]) == (1, 1), out
s["diff_unlocked"][0] = 2; E.exec_command(s, "area 1"); assert (s["area"], s["diff"]) == (0, 1)   # giữ độ khó
E.exec_command(s, "area 2"); assert (s["area"], s["diff"]) == (1, 1)
s["diff"] = 1; s["diff_unlocked"][0] = 1; E.exec_command(s, "area 1"); assert s["diff"] == 0  # kẹp về độ khó đã mở
E.exec_command(s, "area 9"); E.exec_command(s, "area x")
assert E.exec_command(s, "area 2 7")

# 4. thắng boss mở khu + độ khó, bậc shop
s = fresh(); E.rng.seed(3)
fight_to_end(s, boss=True, god=True)
assert s["unlocked_area"] == 1 and s["diff_unlocked"][0] == 2 and s["best_diff"] == 1
assert E.shop_tier_cap(s) == 2
E.exec_command(s, "area 2 1"); t[0] += 10_000; fight_to_end(s, boss=True, god=True)
assert s["unlocked_area"] == 2 and E.shop_tier_cap(s) == 3
E.exec_command(s, "area 3 1"); t[0] += 10_000; fight_to_end(s, boss=True, god=True)
assert s["cleared"]
E.exec_command(s, "area 1 2"); t[0] += 10_000; fight_to_end(s, boss=True, god=True)
assert s["best_diff"] == 2 and E.shop_tier_cap(s) == 4, (s["best_diff"], E.shop_tier_cap(s))
E.exec_command(s, "area 1 3"); t[0] += 10_000; fight_to_end(s, boss=True, god=True)
assert E.shop_tier_cap(s) == 5
s["gold"] = 10_000
assert "Đã mua" in E.exec_command(s, "buy w5")[0] and s["gear"]["w"] == 5
assert "chưa lên kệ" not in E.exec_command(s, "buy a5")[0]

# 4b. mua đồ chưa mở
s2 = fresh(); s2["gold"] = 9999
assert "chưa lên kệ" in E.exec_command(s2, "buy w2")[0]
assert "đã có" in E.exec_command(s2, "buy w1")[0] or s2["gear"]["w"] == 1
assert "đã có" in E.exec_command(s2, "buy w1")[0]

# 5. timeout sau 5 trận
s = fresh(); E.rng.seed(5); t[0] = 5000.0
for i in range(cfg.FIGHTS_PER_BREAK):
    assert E.lock_remaining(s) == 0, i
    fight_to_end(s, god=True)
assert E.lock_remaining(s) == cfg.BREAK_SECONDS and s["fights"] == 0
msg = E.exec_command(s, "hunt")[0]; assert "nghỉ lấy sức" in msg and not s["battle"]
assert "đang nghỉ" not in E.exec_command(s, "shop")[0]
E.exec_command(s, "buy hp"); E.exec_command(s, "area 1"); E.exec_command(s, "rest")
t[0] += cfg.BREAK_SECONDS - 1; assert E.lock_remaining(s) == 1
t[0] += 1; assert E.lock_remaining(s) == 0
assert s["battle"] is None; E.exec_command(s, "hunt"); assert s["battle"]

# 6. chết: mất 10% vàng, khóa 30 phút, hunt/boss bị chặn nhưng shop/rest vẫn dùng được
s = fresh(); t[0] += 100_000; s["gold"] = 1000; E.exec_command(s, "hunt")
s["battle"]["enemy"].update(atk=10_000, dex=0); s["battle"]["enemy"]["hp"] = 99999
s["hp"] = 1
while s["battle"]: E.exec_command(s, "atk")
assert s["gold"] == 900 and s["deaths"] == 1 and E.lock_remaining(s) == cfg.DEATH_LOCK_SECONDS
assert s["lock_reason"] == "death" and s["hp"] > 1
assert "hồi phục sau khi gục ngã" in E.exec_command(s, "boss")[0]
assert "Cửa hàng" in E.exec_command(s, "shop")[0]
assert "Bạn nghỉ ở quán trọ" in E.exec_command(s, "rest")[0]
t[0] += cfg.DEATH_LOCK_SECONDS; assert E.lock_remaining(s) == 0

# 7. save/migrate round trip (kể cả đang giữa trận)
s = fresh(); t[0] += 100_000; E.exec_command(s, "hunt")
s2 = E.migrate(json.loads(json.dumps(s))); assert s2 == s
assert E.migrate({"v": 1}) is None and E.migrate("x") is None

# 8. lệnh lặt vặt
s = fresh()
assert "bên trái" in E.exec_command(s, "inv")[0] and "bên trái" in E.exec_command(s, "profile")[0]
assert "Không hiểu" in E.exec_command(s, "xyz")[0]
assert "chưa ở trong trận" in E.exec_command(s, "atk")[0]
assert "Thao tác này xóa" in E.exec_command(s, "reset")[0]
assert E.exec_command(s, "reset")[0].startswith("Đã xóa") and s["setup"] == "name"

# ===== Tính năng đợt 3: điểm kỹ năng, Luck, esc, hoàn tiền, vật phẩm trong trận =====
orig_chance = E.chance
t[0] += 1_000_000

# 9. lên cấp cho điểm, mở kỹ năng ở cấp 10 và 20
s = fresh("archer"); out = []
E._add_exp(s, 25 * 9 + 5 * 81 + 25 * 8 + 5 * 64 + 1, out)  # đủ để lên vài cấp
assert s["lv"] >= 3 and s["points"] == s["lv"] - 1
s["lv"] = 9; s["exp"] = E.next_exp(9) - 1; s["points"] = 0; out = []
E._add_exp(s, 1, out)
assert s["lv"] == 10 and s["points"] == 1 and any("Mở kỹ năng mới: Mưa Tên" in m for m in out), out
assert [E.skill_info(s, i)["unlocked"] for i in range(3)] == [True, True, False]

# 10. add: cộng chỉ số, HP/MP +10 mỗi điểm
s = fresh("knight"); s["points"] = 6
b0 = E.stats(s)
assert "chỉ có 6" in E.exec_command(s, "add atk 9")[0]
E.exec_command(s, "add atk 2"); E.exec_command(s, "add hp 2"); E.exec_command(s, "add luk"); E.exec_command(s, "add mp")
b1 = E.stats(s)
assert (b1["atk"] - b0["atk"], b1["max_hp"] - b0["max_hp"], b1["luck"] - b0["luck"], b1["max_mp"] - b0["max_mp"]) == (2, 20, 1, 10), (b0, b1)
assert s["points"] == 0 and "Dùng:" in E.exec_command(s, "add xyz")[0]

# 11. upgrade kỹ năng: 2 điểm, khóa theo cấp, tối đa 10 lần
s = fresh("knight"); s["points"] = 5
assert "Tăng 50% DEF trong 3 lượt" == E.skill_info(s, 0)["desc"]
assert "mở ở cấp 10" in E.exec_command(s, "upgrade 2")[0] and s["points"] == 5
assert "lên bậc 1" in E.exec_command(s, "upgrade 1")[0] and s["points"] == 3
assert E.skill_info(s, 0)["desc"] == "Tăng 55% DEF trong 3 lượt"
E.exec_command(s, "up 1"); assert s["points"] == 1 and "cần 2" in E.exec_command(s, "upgrade 1")[0]
s["points"] = 99; s["skill_up"][0] = cfg.SKILL_MAX_UPGRADE
assert "tối đa" in E.exec_command(s, "upgrade 1")[0]

# 12. skill strike: sát thương = floor(ATK*hệ số) - DEF, luôn trúng
s = fresh("archer"); s["lv"] = 10; t[0] += 10**6
E.chance = lambda p: False
E.exec_command(s, "hunt"); e = s["battle"]["enemy"]; e.update(hp=10**6, max_hp=10**6, def_=0); e["def"] = 4; e["atk"] = 1; e["dex"] = 0
s["mp"] = E.stats(s)["max_mp"]; hp0 = e["hp"]; atk = E.stats(s)["atk"]
E.exec_command(s, "skill 2")
assert hp0 - e["hp"] == int(atk * 2.2) - 4, (hp0 - e["hp"], atk)
s["lv"] = 5; assert "mở ở cấp 20" in E.exec_command(s, "skill 3")[0] or "mở ở cấp" in E.exec_command(s, "skill 3")[0]
assert "Dùng:" in E.exec_command(s, "skill 7")[0]
# heal và buff vẫn chạy
c = fresh("priestess"); t[0] += 10**6; E.exec_command(c, "hunt"); c["battle"]["enemy"].update(atk=1, dex=0); c["hp"] = 10
E.exec_command(c, "skill"); assert c["hp"] > 10
k = fresh("knight"); t[0] += 10**6; E.exec_command(k, "hunt"); k["battle"]["enemy"].update(atk=1, dex=0)
E.exec_command(k, "skill"); assert "def" in k["battle"]["buffs"] and "ang có hiệu ứng" in E.exec_command(k, "skill")[0]
E.chance = orig_chance

# 13. Luck: crit và rớt đồ
assert E.crit_chance(6) == 9 and E.crit_chance(1000) == cfg.CRIT_CAP
s = fresh("archer"); s["inv"] = {"hp": 0, "mp": 0, "atk": 0, "def": 0}
E.chance = lambda p: False; E._roll_drops(s, False, []); assert sum(s["inv"].values()) == 0
E._roll_drops(s, True, []); assert sum(s["inv"].values()) == 1            # boss luôn rớt ít nhất 1
E.chance = lambda p: True; E._roll_drops(s, False, []); assert sum(s["inv"].values()) == 2
probs = []; E.chance = lambda p: probs.append(p) or False; E._roll_drops(s, False, [])
assert probs[0] == cfg.DROP_BASE + E.stats(s)["luck"] * cfg.DROP_PER_LUCK
E.chance = orig_chance

# 14. esc: tỉ lệ theo Luck, boss giảm nửa, thành công không thưởng, thất bại bị đánh
s = fresh("archer"); t[0] += 10**6; E.exec_command(s, "hunt")
s["battle"]["enemy"].update(luck=2, atk=1, dex=0)
E.chance = lambda p: True; g0 = s["gold"]
out = E.exec_command(s, "esc"); assert s["battle"] is None and s["gold"] == g0 and "trốn thoát" in out[0] and "50%" in out[0], out
assert s["fights"] >= 1
t[0] += 10**6; E.exec_command(s, "hunt"); s["battle"]["enemy"].update(luck=2, atk=1, dex=0); e_t = s["battle"]["e_turns"]
E.chance = lambda p: False
out = E.exec_command(s, "flee"); assert s["battle"] and "chặn lại" in out[0] and s["battle"]["e_turns"] == e_t + 1
s["battle"] = None; t[0] += 10**6; E.exec_command(s, "boss"); s["battle"]["enemy"].update(luck=2, atk=1, dex=0)
out = E.exec_command(s, "esc"); assert "25%" in out[0], out       # 50% x 0.5
E.chance = orig_chance
assert "Không có trận" in E.exec_command(fresh(), "esc")[0]

# 15. hoàn 75% khi nâng cấp trang bị
s = fresh("knight"); s["unlocked_area"] = 2; s["gold"] = 5000
E.exec_command(s, "buy w1"); g = s["gold"]
row = [l for l in E.exec_command(s, "shop")[0].split("\n") if l.startswith("w2")][0]
assert "(trả 183g)" in row, row
out = E.exec_command(s, "buy w2")[0]; assert g - s["gold"] == 220 - 37 and s["gear"]["w"] == 2 and "Hoàn 37" in out, out
g = s["gold"]; E.exec_command(s, "buy w3"); assert g - s["gold"] == 700 - math.floor(220 * 0.75)
s["gold"] = 10; assert "bạn có 10" in E.exec_command(s, "buy a1")[0]
s["gold"] = 100; s["gear"]["a"] = 0; E.exec_command(s, "buy a1")  # lần đầu: không hoàn
assert s["gold"] == 60

# 16. vật phẩm trong trận: bình máu/mana không mất lượt, thuốc buff bị chặn
s = fresh("knight"); t[0] += 10**6; E.exec_command(s, "hunt")
s["battle"]["enemy"].update(atk=1, dex=0); s["inv"].update(hp=2, mp=1, atk=1)
s["hp"] = 50; s["mp"] = 5; et = s["battle"]["e_turns"]; eh = s["battle"]["enemy"]["hp"]
out = E.exec_command(s, "item hp"); assert s["hp"] > 50 and s["battle"]["e_turns"] == et and s["inv"]["hp"] == 1
assert out[-1].startswith("Chọn:") and "esc" in out[-1]
E.exec_command(s, "item mp"); assert s["mp"] > 5 and s["battle"]["e_turns"] == et
out = E.exec_command(s, "item atk"); assert "ngoài trận" in out[0] and s["inv"]["atk"] == 1 and s["pot_buff"]["atk"] == 0
E.exec_command(s, "item hp"); E.exec_command(s, "item hp")   # hết bình
assert s["battle"]["e_turns"] == et
s["battle"] = None; E.exec_command(s, "use atk"); assert s["pot_buff"]["atk"] == 3 and s["inv"]["atk"] == 0

# 17. save cũ (v2) được nâng cấp, tặng điểm bù
old = fresh("archer"); old["lv"] = 7; old["v"] = 2
for k in ("points", "alloc", "skill_up"): old.pop(k)
m = E.migrate(json.loads(json.dumps(old)))
assert m["v"] == 3 and m["points"] == 6 and m["skill_up"] == [0, 0, 0] and m["alloc"]["hp"] == 0
assert E.migrate({"v": 1}) is None

print("ALL OK")
