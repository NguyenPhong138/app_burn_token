"""Trang bị (5 bậc, nâng cấp ở cửa hàng) và vật phẩm.

Mỗi ô (w vũ khí, a giáp, b giày) có bảng giá chung và bảng riêng theo class ("_default" dùng cho class không có bảng riêng).
Nâng từ bậc t lên t+1 tốn: giá bậc t+1 - 75% giá bậc t (SELL_REFUND).
Bậc tối đa mở theo tiến độ: khu đã mở + 1, thêm 1 khi hạ boss Bình thường, thêm 1 khi hạ boss Cựu binh (tối đa 5).
"""

GEAR = {
    "w": {
        "slot": "Vũ khí", "price": [50, 220, 700, 1800, 4000],
        "classes": {
            "knight":    {"names": ["Kiếm sắt cùn", "Kiếm thép rèn", "Kiếm Dwarf", "Kiếm Mithril", "Kiếm Long Cốt"],
                          "atk": [4, 9, 16, 26, 40], "def": [2, 4, 7, 11, 16]},
            "priestess": {"names": ["Gậy sồi", "Trượng bạc", "Trượng Nguyệt Quang", "Trượng Thánh Dương", "Trượng Tinh Tú"],
                          "atk": [4, 9, 16, 26, 40], "mp": [10, 20, 35, 55, 80]},
            "archer":    {"names": ["Cung săn", "Cung thủy tùng", "Cung Elf", "Cung Phong Linh", "Cung Thiên Lang"],
                          "atk": [4, 9, 16, 26, 40], "dex": [1, 2, 4, 6, 9]},
            "mage":      {"names": ["Đũa gỗ", "Pháp trượng đồng", "Pháp trượng Hỏa Ngọc", "Pháp trượng Sấm Sét", "Pháp trượng Hỗn Mang"],
                          "atk": [5, 10, 18, 29, 44], "res": [1, 2, 4, 6, 9]},
        },
    },
    "a": {
        "slot": "Giáp", "price": [40, 180, 560, 1500, 3500],
        "classes": {
            "knight":    {"names": ["Giáp da dày", "Giáp xích", "Giáp thép", "Giáp Mithril", "Giáp Long Lân"],
                          "hp": [30, 70, 125, 200, 310], "def": [3, 6, 11, 17, 26], "res": [1, 2, 4, 6, 9]},
            "priestess": {"names": ["Áo vải lanh", "Áo tu sĩ", "Áo choàng thánh", "Thánh y Bạch Kim", "Thánh y Thiên Sứ"],
                          "hp": [20, 50, 95, 160, 250], "def": [1, 3, 6, 10, 15], "res": [2, 5, 8, 12, 17]},
            "mage":      {"names": ["Áo choàng vải", "Áo choàng phù văn", "Áo choàng tinh tú", "Pháp bào Hư Không", "Pháp bào Thiên Văn"],
                          "hp": [18, 45, 85, 145, 230], "def": [1, 2, 5, 8, 12], "res": [3, 6, 10, 14, 20]},
            "_default":  {"names": ["Giáp da", "Giáp da thuộc", "Giáp vảy", "Giáp Elf", "Giáp Phong Lang"],
                          "hp": [25, 60, 110, 180, 280], "def": [2, 5, 9, 15, 23], "res": [1, 3, 5, 8, 12]},
        },
    },
    "b": {
        "slot": "Giày", "price": [30, 120, 400, 1000, 2500],
        "classes": {
            "knight":    {"names": ["Ủng sắt", "Ủng thép", "Ủng Dwarf", "Ủng Mithril", "Ủng Long Cốt"],
                          "hp": [10, 25, 45, 75, 115], "def": [2, 3, 5, 8, 12]},
            "_default":  {"names": ["Giày vải", "Giày da", "Giày sắt", "Giày Gió", "Giày Phong Vũ"],
                          "dex": [1, 2, 4, 6, 9], "def": [1, 2, 3, 5, 8]},
        },
    },
}

ITEMS = {
    "hp":     {"name": "Bình máu",       "price": 25,  "desc": "Hồi 40% HP tối đa cho người đang tới lượt (ngoài trận: người thấp máu nhất)"},
    "mp":     {"name": "Bình mana",      "price": 30,  "desc": "Hồi 40% mana tối đa"},
    "atk":    {"name": "Thuốc sức mạnh", "price": 50,  "desc": "+25% ATK cả đội trong 3 trận"},
    "def":    {"name": "Thuốc bền da",   "price": 50,  "desc": "+25% DEF cả đội trong 3 trận"},
    "revive": {"name": "Cuộn hồi sinh",  "price": 400, "desc": "Chỉ dùng trong trận: hồi sinh một đồng đội đã gục với 30% HP"},
}
