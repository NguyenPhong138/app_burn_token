"""Sự kiện cho hoạt cảnh. Engine gọi emit() khi có chuyện xảy ra trong trận, giao diện gọi drain() để lấy ra và diễn.

Mỗi sự kiện là dict có khóa "kind", ví dụ:
  battle_start  enemy, sprite, boss, first ("hero"/"enemy")
  attack        src ("hero"/"enemy"), move ("atk"/"skill"/"heavy"), dtype, dmg, crit, miss, hp, max_hp
  heal          target, amount        buff   target, stat, label
  dot           target, dmg, hp       regen  target, amount, hp
  enrage        enemy                 potion item
  win           gold, exp             lose
  flee          ok                    levelup lv
  drop          item
"""
_queue = []


def emit(kind, **data):
    data["kind"] = kind
    _queue.append(data)


def drain():
    out = list(_queue)
    _queue.clear()
    return out
