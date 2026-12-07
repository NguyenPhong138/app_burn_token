"""Class nhân vật. g = chỉ số tăng thêm mỗi cấp.

atk_type: loại sát thương đòn thường, "phys" (trừ DEF) hoặc "arts" (giảm theo RES).
unlock:   None = chọn được ngay; "boss:<khu>" = mở khi hạ boss khu đó (tính từ 1).

Kiểu kỹ năng (base + per * bậc nâng):
  strike  gây base lần ATK, luôn trúng, loại `dtype`. Có thể kèm `debuff` lên quái:
          {"stats": [...], "mul": hệ số (0.7 = giảm 30%), "per": đổi hệ số mỗi bậc, "turns": số lượt của quái}
  buff    nhân chỉ số `stat` trong `turns` lượt của người nhận; target "self" hoặc "party"
  heal    hồi base phần HP tối đa; target "lowest" (người thấp máu nhất) hoặc "party"
  hot     hồi máu theo lượt cho cả đội: mỗi vòng hồi base phần HP tối đa và `mp` mana, trong `turns` vòng
  taunt   khiêu khích `turns` lượt của quái, nhận khiên ảo = base phần HP tối đa, RES nhân res_base + res_per * bậc
"""

CLASSES = {
    "knight": {
        "label": "Hiệp sĩ", "hp": 150, "mp": 30, "atk": 10, "def": 8, "res": 3, "dex": 5, "luck": 3, "unlock": None,
        "g": {"hp": 18, "mp": 3, "atk": 2, "def": 2, "res": 0.5, "dex": 1, "luck": 0.5},
        "atk_type": "phys",
        "skills": [
            {"name": "Khiêu Khích", "req": 1, "cost": 12, "type": "taunt", "turns": 3, "base": 0.12, "per": 0.01,
             "res_base": 1.3, "res_per": 0.03},
            {"name": "Đập Khiên", "req": 8, "cost": 22, "type": "strike", "dtype": "phys", "base": 1.8, "per": 0.10},
            {"name": "Pháo Đài Bất Khuất", "req": 14, "cost": 30, "type": "buff", "target": "party", "stat": "def",
             "base": 1.35, "per": 0.03, "turns": 3},
        ],
        "blurb": "Tanker: khiêu khích quái đánh vào mình, có khiên ảo. Tăng DEF cho cả đội.",
    },
    "priestess": {
        "label": "Nữ tư tế", "hp": 120, "mp": 80, "atk": 9, "def": 5, "res": 12, "dex": 6, "luck": 5, "unlock": None,
        "g": {"hp": 14, "mp": 8, "atk": 2, "def": 1, "res": 1, "dex": 1, "luck": 0.5},
        "atk_type": "arts",
        "skills": [
            {"name": "Ánh Sáng Chữa Lành", "req": 1, "cost": 18, "type": "heal", "target": "lowest", "base": 0.35, "per": 0.03},
            {"name": "Mưa Thánh", "req": 8, "cost": 26, "type": "hot", "turns": 3, "base": 0.07, "per": 0.005, "mp": 4},
            {"name": "Phúc Lành", "req": 14, "cost": 45, "type": "heal", "target": "party", "base": 0.35, "per": 0.03},
        ],
        "blurb": "Hỗ trợ: đánh phép, hồi máu một người, hồi máu theo lượt và hồi cả đội.",
    },
    "archer": {
        "label": "Cung thủ", "hp": 100, "mp": 50, "atk": 12, "def": 5, "res": 5, "dex": 9, "luck": 6, "unlock": None,
        "g": {"hp": 11, "mp": 5, "atk": 3, "def": 1, "res": 0.6, "dex": 2, "luck": 0.7},
        "atk_type": "phys",
        "skills": [
            {"name": "Tập Trung", "req": 1, "cost": 12, "type": "buff", "target": "self", "stat": "atk", "base": 1.4, "per": 0.04, "turns": 3},
            {"name": "Mưa Tên", "req": 8, "cost": 26, "type": "strike", "dtype": "phys", "base": 2.2, "per": 0.10},
            {"name": "Ngắm Tử Thần", "req": 14, "cost": 38, "type": "buff", "target": "self", "stat": "atk", "base": 1.8, "per": 0.08, "turns": 4},
        ],
        "blurb": "Sát thương vật lý cao, DEX cao giúp đi trước, né và trốn thoát.",
    },
    "mage": {
        "label": "Pháp sư", "hp": 85, "mp": 90, "atk": 14, "def": 3, "res": 15, "dex": 7, "luck": 5, "unlock": "boss:3",
        "g": {"hp": 9, "mp": 9, "atk": 3.2, "def": 0.6, "res": 1.2, "dex": 1, "luck": 0.5},
        "atk_type": "arts",
        "skills": [
            {"name": "Cầu Lửa", "req": 1, "cost": 14, "type": "strike", "dtype": "arts", "base": 1.8, "per": 0.10},
            {"name": "Cầu Băng", "req": 8, "cost": 18, "type": "strike", "dtype": "arts", "base": 1.2, "per": 0.06,
             "debuff": {"stats": ["dex"], "mul": 0.6, "per": -0.02, "turns": 3}},
            {"name": "Dây Leo", "req": 14, "cost": 24, "type": "strike", "dtype": "arts", "base": 0.6, "per": 0.04,
             "debuff": {"stats": ["def", "res"], "mul": 0.65, "per": -0.02, "turns": 3}},
        ],
        "blurb": "Máu và DEF thấp, ATK và RES cao. Phép lửa, băng làm chậm, dây leo phá giáp.",
    },
}

# Màu nhân vật pixel theo class. Khóa: H tóc/mũ, h bóng tóc, S da, B áo, b bóng áo, L quần/váy, W vũ khí, w bóng vũ khí
SPRITE_PALETTES = {
    "knight":    {"H": "#a9b3bc", "h": "#6f7a85", "S": "#f1c9a0", "B": "#3d64a8", "b": "#26437a", "L": "#585e6c", "W": "#d9dde2", "w": "#8a6a3a"},
    "priestess": {"H": "#f2cf5b", "h": "#c89a2e", "S": "#f6d4b2", "B": "#f0ece2", "b": "#c9a646", "L": "#e1dccf", "W": "#e8d27a", "w": "#7a5a2c"},
    "archer":    {"H": "#3f8a3f", "h": "#2a5e2c", "S": "#eac29a", "B": "#7a9c3c", "b": "#6a4a2a", "L": "#5b4128", "W": "#9a6a34", "w": "#e0d6b8"},
    "mage":      {"H": "#7a3ab0", "h": "#521f80", "S": "#f0c8a8", "B": "#4a3aa0", "b": "#2e2470", "L": "#3a2e80", "W": "#ff8a3a", "w": "#6a4a2a",
                  "P": "#7a3ab0"},
}

# Tên ngẫu nhiên cho đồng đội chiêu mộ ở nhà nghỉ
RECRUIT_NAMES = {
    "knight":    ["Roland", "Gareth", "Bá Hùng", "Tráng Sĩ Kiên", "Aldric", "Bors"],
    "priestess": ["Elina", "Thanh Tâm", "Seraphine", "Liora", "Ánh Nguyệt", "Mira"],
    "archer":    ["Lyra", "Phong Vũ", "Kaelen", "Sylas", "Thu Nhạn", "Rowan"],
    "mage":      ["Merlin", "Hỏa Linh", "Zara", "Ignis", "Băng Tâm", "Orin"],
}
