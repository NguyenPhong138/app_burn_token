"""Đi tiếp: ngã ba 3 hướng, bảng D20 cho mỗi loại đường, rương, nghỉ chân, báo động, thanh mệt.

Mỗi lần bấm Đi tiếp, đội gặp ngã ba 3 hướng (Trái, Giữa, Phải). Mỗi hướng có một dấu hiệu cho biết loại đường.
Chọn hướng xong tung 1D20 rồi tra bảng của loại đường đó.
Bảng: danh sách (số lớn nhất, kết quả), tra từ trên xuống, lấy dòng đầu tiên có số >= kết quả tung.
  fight  đánh quái (1-3 con)          event  gặp sự kiện (D20 theo class)
  loot   rương vàng + 1 bình                 camp   nghỉ chân, hồi một ít HP/mana
Tung ra 1 (cộng thêm mức báo động) là bị phục kích: quái đi trước cả vòng đầu.
"""

FORK_DIRS = ["Trái", "Giữa", "Phải"]

PATHS = {
    "beast": {"label": "Dấu chân quái", "hint": "Nhiều quái, nhiều EXP",
              "table": [(14, "fight"), (17, "event"), (19, "loot"), (20, "camp")]},
    "trail": {"label": "Đường mòn", "hint": "Cân bằng",
              "table": [(10, "fight"), (15, "event"), (18, "loot"), (20, "camp")]},
    "light": {"label": "Ánh sáng lạ", "hint": "Hay gặp sự kiện",
              "table": [(7, "fight"), (17, "event"), (19, "loot"), (20, "camp")]},
}
OUTCOME_LABEL = {"fight": "Gặp quái", "ambush": "Bị phục kích", "event": "Sự kiện", "loot": "Rương", "camp": "Nghỉ chân"}

ALARM_MAX = 3            # báo động: mỗi mức +1 vào ngưỡng phục kích và chuyển 10% tỉ trọng 1 quái sang 3 quái
ALARM_ENEMY_SHIFT = 10

LOOT_GOLD = 3            # rương: vàng = 3 x "đơn vị vàng" của khu (vàng trung bình một con quái, đã nhân độ khó)
CAMP_HEAL = 0.25         # nghỉ chân: hồi 25% HP và mana cho người còn đứng
CAMP_REST_SECONDS = 60   # nghỉ chân còn giảm thanh mệt 60 giây

FATIGUE_PER_STEP = 30    # bước đi không đánh nhau (sự kiện, rương, nghỉ chân) cộng 30 giây thanh mệt; đánh nhau cộng FATIGUE_PER_FIGHT

# ---------- sự kiện ----------
EVENTS_PER_JOURNEY = 2   # mỗi hành trình (tới lần ghé nhà nghỉ kế tiếp) chỉ gặp 2 loại sự kiện của mỗi khu, lặp lại được
NAT20_GOLD = 1           # tung 20: thành công và thưởng thêm 1 đơn vị vàng
NAT1_HP = 5              # tung 1: thất bại và người làm mất thêm 5% HP
EVENT_BUFF_TURNS = 3     # buff/debuff "trận kế tiếp" kéo dài 3 lượt của người nhận
LIGHT_POISON = 0.05      # Nhiễm độc nhẹ: đầu trận kế tiếp trúng độc, mỗi lượt mất 5% HP tối đa, 3 lượt

# ---------- quái tung hiệu ứng xấu (đặc tính quái) ----------
# đòn đánh thường trúng sẽ gắn hiệu ứng lên người bị đánh (nếu họ chưa có), trong 2 lượt của họ
MONSTER_DEBUFFS = {
    "fear": {"stat": "atk", "mul": 0.8, "label": "Sợ hãi"},
    "haunt": {"stat": "res", "mul": 0.75, "label": "Ám ảnh"},
    "daze": {"stat": "dex", "mul": 0.6, "label": "Choáng váng"},
}
MONSTER_DEBUFF_TURNS = 2
