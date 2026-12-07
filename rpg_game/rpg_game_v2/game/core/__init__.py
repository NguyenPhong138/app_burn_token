"""Lõi game, không phụ thuộc giao diện.

  dice.py      ngẫu nhiên và đồng hồ (test thay ở đây)
  events.py    sự kiện cho hoạt cảnh
  stats.py     chỉ số thành viên, trang bị, kỹ năng, quái, khóa thời gian
  state.py     state mới, thành viên mới, nâng cấp save cũ
  combat.py    trận đánh nhiều người, công thức sát thương, boss
  party.py     đội hình, chiêu mộ, nhà nghỉ
  town.py      cửa hàng, nâng cấp đồ, nghỉ, cộng điểm, khu vực
  ai.py        tự chọn hành động (nút Tự động, bot)
  explore.py   Đi tiếp: ngã ba, tung D20, sự kiện, hiệu ứng chờ trận kế
  commands.py  exec_command(state, "lệnh")
"""
from . import ai, combat, dice, events, explore, party, town  # noqa: F401
from .commands import HELP, auto_allowed, class_intro, exec_command, greeting  # noqa: F401
from .state import SAVE_VERSION, full_heal, migrate, new_game, new_member, slot_summary  # noqa: F401
from .stats import (AREAS, CLASSES, DIFFS, DTYPE_LABEL, GEAR, GEAR_SLOTS, ITEMS, NUM_SKILLS, STAT_LABEL,  # noqa: F401
                    TRAIT_LABEL, alive, area_label, class_unlocked, crit_chance, dodge_chance, enemy_stats, fatigue_count,
                    fatigue_left, fmt_time, gear_item, lock_remaining, main_member, member, next_exp, rest_cost,
                    shop_tier_cap, skill_info, stats, unlocked_skills)
from .stats import party as party_members  # noqa: F401
