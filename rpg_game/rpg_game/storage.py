"""Lưu và tải tiến trình theo slot. Mỗi slot là một file riêng nên xóa hoặc hỏng một slot không ảnh hưởng slot khác.

Thư mục lưu: ~/.rpg_exe/ (đổi bằng biến môi trường RPG_HOME). Mỗi lần ghi, bản cũ được giữ lại thành .bak.
"""
import json
import os
import shutil
from pathlib import Path

import config as cfg
import engine

SLOT_COUNT = cfg.SLOT_COUNT


def base_dir():
    return Path(os.environ.get("RPG_HOME") or (Path.home() / ".rpg_exe"))


def slot_path(n):
    return base_dir() / f"slot{n}.json"


def avatars_dir():
    return base_dir() / "avatars"


def avatar_path(n):
    return avatars_dir() / f"slot{n}.png"


def _bak_path(n):
    return base_dir() / f"slot{n}.json.bak"


def _read(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return engine.migrate(json.load(f))
    except (OSError, ValueError):
        return None


def migrate_legacy():
    """Save.json của bản chưa có slot trở thành slot 1 (nếu slot 1 còn trống)."""
    old = base_dir() / "save.json"
    try:
        if old.exists() and not slot_path(1).exists():
            os.replace(old, slot_path(1))
    except OSError:
        pass


def load_slot(n):
    """Trả về state của slot, hoặc None nếu slot trống. File chính hỏng thì đọc bản .bak."""
    main = slot_path(n)
    s = _read(main)
    if s:
        return s
    s = _read(_bak_path(n))
    if s:
        return s
    try:
        if main.exists():  # file hỏng và không có bản sao lưu dùng được: giữ lại để người dùng cứu dữ liệu
            os.replace(main, main.with_suffix(".json.corrupt"))
    except OSError:
        pass
    return None


def save_slot(n, state):
    try:
        p = slot_path(n)
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            shutil.copyfile(p, _bak_path(n))
        tmp = p.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, p)  # ghi xong mới thay file cũ, tránh hỏng save khi tắt giữa chừng
    except OSError:
        pass


def delete_slot(n):
    """Xóa slot cùng avatar của slot đó."""
    for p in (slot_path(n), _bak_path(n), avatar_path(n)):
        try:
            p.unlink()
        except OSError:
            pass


def summaries():
    """Danh sách SLOT_COUNT phần tử: dict {title, detail} hoặc None nếu slot trống."""
    out = []
    for n in range(1, SLOT_COUNT + 1):
        s = load_slot(n)
        out.append(engine.slot_summary(s) if s else None)
    return out


def last_slot():
    try:
        with open(base_dir() / "meta.json", "r", encoding="utf-8") as f:
            n = int(json.load(f).get("last"))
        return n if 1 <= n <= SLOT_COUNT else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def set_last_slot(n):
    try:
        base_dir().mkdir(parents=True, exist_ok=True)
        with open(base_dir() / "meta.json", "w", encoding="utf-8") as f:
            json.dump({"last": n}, f)
    except OSError:
        pass
