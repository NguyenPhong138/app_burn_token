"""Mọi con số cân bằng game, chia theo chủ đề:

  balance.py  thời gian chờ, thanh mệt, party, công thức sát thương, boss, đặc tính quái, Luck/DEX
  classes.py  class nhân vật, kỹ năng, màu sprite, tên đồng đội
  areas.py    khu vực, quái, boss, độ khó
  gear.py     trang bị và vật phẩm
  ui.py       tốc độ hoạt cảnh
  explore.py  Đi tiếp: ngã ba 3 hướng, bảng D20, rương, nghỉ chân, báo động, quái tung hiệu ứng xấu
  events.py   24 sự kiện D20 (6 mỗi khu)

Code khác chỉ cần `from game import config as cfg` rồi dùng cfg.TÊN.
"""
from .balance import *  # noqa: F401,F403
from .classes import CLASSES, RECRUIT_NAMES, SPRITE_PALETTES  # noqa: F401
from .areas import AREAS, DIFFICULTIES  # noqa: F401
from .gear import GEAR, ITEMS  # noqa: F401
from .ui import ANIM_SPEED, WALK_SECONDS, SCENE_TILES  # noqa: F401
from .explore import *  # noqa: F401,F403
from .events import EVENTS  # noqa: F401
