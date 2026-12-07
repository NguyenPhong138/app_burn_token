"""Kiểm thử slot lưu: python tests/test_storage.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["RPG_HOME"] = tempfile.mkdtemp()
from game import core as E  # noqa: E402
from game import storage as S  # noqa: E402

home = Path(os.environ["RPG_HOME"])

def mk(name, cls, lv=1):
    s = E.new_game(); E.exec_command(s, name); E.exec_command(s, cls); s["roster"][cls]["lv"] = lv; return s

# slot trống
assert S.load_slot(1) is None and S.summaries() == [None] * 5 and S.last_slot() is None

# lưu và tải độc lập từng slot
a, b = mk("Aria", "archer", 7), mk("Bo", "knight", 3)
assert S.save_slot(1, a) and S.save_slot(3, b)
assert S.load_slot(1) == a and S.load_slot(3) == b and S.load_slot(2) is None
sm = S.summaries()
assert sm[0] == {"title": "Aria", "detail": "Cung thủ · cấp 7 · Rừng Sương Mù · Tân thủ", "name": "Aria", "cls": "archer"} and sm[1] is None and sm[2]["title"] == "Bo"

# slot đang tạo dở
half = E.new_game(); E.exec_command(half, "Cy"); S.save_slot(4, half)
assert S.summaries()[3] == {"title": "Cy", "detail": "Chưa chọn class", "name": "Cy", "cls": None}
fresh = E.new_game(); assert E.slot_summary(fresh)["detail"] == "Đang tạo nhân vật"

# ghi đè giữ bản .bak của lần trước; file chính hỏng thì đọc .bak
a2 = json.loads(json.dumps(a)); a2["gold"] = 999
S.save_slot(1, a2)
assert (home / "slot1.json.bak").exists()
(home / "slot1.json").write_text("{hỏng", encoding="utf-8")
got = S.load_slot(1); assert got == a, "phải đọc lại bản sao lưu"
# cả hai hỏng: trả None và giữ file hỏng để cứu
(home / "slot1.json").write_text("xx", encoding="utf-8"); (home / "slot1.json.bak").write_text("yy", encoding="utf-8")
assert S.load_slot(1) is None and (home / "slot1.json.corrupt").exists() and not (home / "slot1.json").exists()

# xóa slot không đụng slot khác
S.delete_slot(3); assert S.load_slot(3) is None and S.load_slot(4) is not None
S.delete_slot(3)  # xóa slot trống không lỗi

# avatar nằm riêng từng slot và bị xóa cùng slot
S.avatars_dir().mkdir(parents=True, exist_ok=True)
S.avatar_path(4).write_bytes(b"png"); S.avatar_path(5).write_bytes(b"png")
S.delete_slot(4); assert not S.avatar_path(4).exists() and S.avatar_path(5).exists()
S.save_slot(4, half)

# last slot
S.set_last_slot(4); assert S.last_slot() == 4
(home / "meta.json").write_text('{"last": 99}'); assert S.last_slot() is None
(home / "meta.json").write_text("rác"); assert S.last_slot() is None

# save cũ (save.json, v2) thành slot 1 khi slot 1 trống
S.delete_slot(1); (home / "slot1.json.corrupt").unlink()
old = {"v": 2, "setup": None, "name": "Cũ", "cls": "priestess", "lv": 6, "exp": 0, "hp": 50, "mp": 50, "gold": 10,
       "area": 0, "diff": 0, "unlocked_area": 0, "diff_unlocked": [1, 1, 1], "best_diff": 0, "gear": {"w": 0, "a": 0, "b": 0},
       "inv": {"hp": 1, "mp": 0, "atk": 0, "def": 0}, "pot_buff": {"atk": 0, "def": 0}, "battle": None}
(home / "save.json").write_text(json.dumps(old), encoding="utf-8")
S.migrate_legacy()
m = S.load_slot(1); assert m["name"] == "Cũ" and m["roster"]["priestess"]["points"] == 5 and not (home / "save.json").exists()
# slot 1 đã có dữ liệu thì không bị đè
(home / "save.json").write_text(json.dumps(old), encoding="utf-8"); S.migrate_legacy()
assert S.load_slot(1)["name"] == "Cũ" and (home / "save.json").exists()

# save của bản 1 (thư mục cũ) được chép sang slot trống, bản gốc giữ nguyên, slot đã có không bị đè
old_home = S.old_dir(); (old_home / "avatars").mkdir(parents=True, exist_ok=True)
v3 = dict(old, v=3, name="BảnMột", cls="archer", lv=9)
(old_home / "slot2.json").write_text(json.dumps(v3), encoding="utf-8")
(old_home / "avatars" / "slot2.png").write_bytes(b"png")
(old_home / "slot1.json").write_text(json.dumps(v3), encoding="utf-8")
S.delete_slot(2); S.migrate_legacy()
m2 = S.load_slot(2); assert m2["name"] == "BảnMột" and m2["v"] == 5 and m2["roster"]["archer"]["alloc"]["res"] == 0
assert (old_home / "slot2.json").exists() and S.avatar_path(2).exists()
assert S.load_slot(1)["name"] == "Cũ"

# 5 slot đầy đủ
for n in range(1, 6): S.save_slot(n, mk(f"P{n}", "knight", n))
assert [x["title"] for x in S.summaries()] == ["P1", "P2", "P3", "P4", "P5"]
# ghi lỗi trả về False thay vì im lặng
os.environ["RPG_HOME"] = str(home / "slot1.json")  # trỏ thư mục lưu vào một file: không tạo được thư mục
assert S.save_slot(1, mk("X", "knight")) is False
os.environ["RPG_HOME"] = str(home)
print("STORAGE OK")
