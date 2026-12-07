"""Kiểm thử slot lưu: python test_storage.py"""
import json
import os
import tempfile
from pathlib import Path

os.environ["RPG_HOME"] = tempfile.mkdtemp()
import engine as E
import storage as S

home = Path(os.environ["RPG_HOME"])

def mk(name, cls, lv=1):
    s = E.new_game(); E.exec_command(s, name); E.exec_command(s, cls); s["lv"] = lv; return s

# slot trống
assert S.load_slot(1) is None and S.summaries() == [None] * 5 and S.last_slot() is None

# lưu và tải độc lập từng slot
a, b = mk("Aria", "archer", 7), mk("Bo", "knight", 3)
S.save_slot(1, a); S.save_slot(3, b)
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
old = mk("Cũ", "priestess", 6); old["v"] = 2
for k in ("points", "alloc", "skill_up"): old.pop(k)
(home / "save.json").write_text(json.dumps(old), encoding="utf-8")
S.migrate_legacy()
m = S.load_slot(1); assert m["name"] == "Cũ" and m["points"] == 5 and not (home / "save.json").exists()
# slot 1 đã có dữ liệu thì không bị đè
(home / "save.json").write_text(json.dumps(old), encoding="utf-8"); S.migrate_legacy()
assert S.load_slot(1)["name"] == "Cũ" and (home / "save.json").exists()

# 5 slot đầy đủ
for n in range(1, 6): S.save_slot(n, mk(f"P{n}", "knight", n))
assert [x["title"] for x in S.summaries()] == ["P1", "P2", "P3", "P4", "P5"]
print("STORAGE OK")
