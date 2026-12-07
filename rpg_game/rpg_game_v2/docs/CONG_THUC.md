# Công thức hiện tại (bản v2) – để thiết kế hệ xúc xắc

🎲 = chỗ đang dùng ngẫu nhiên. 🎯 = tung D20 hiện trên màn hình (Đi tiếp và sự kiện, mục 10). Mọi số nằm trong `game/config/balance.py`, `classes.py`, `areas.py`.

## 1. Chỉ số nhân vật
- Chỉ số = gốc của class + tăng mỗi cấp × (cấp − 1) (làm tròn xuống), cộng trang bị, điểm cộng tay, thuốc, buff trong trận.
- Mỗi điểm kỹ năng: +1 ATK/DEF/RES/DEX/Luck, hoặc +10 HP/MP. Lên 1 cấp được 1 điểm. Nâng kỹ năng tốn 2 điểm, tối đa bậc 10.
- EXP cần để lên cấp tiếp: `25 × cấp + 5 × cấp²`

| Class | HP | MP | ATK | DEF | RES | DEX | Luck | Mỗi cấp |
|---|---|---|---|---|---|---|---|---|
| Hiệp sĩ | 150 | 30 | 10 | 8 | 3 | 5 | 3 | HP+18 MP+3 ATK+2 DEF+2 RES+0.5 DEX+1 Luck+0.5 |
| Nữ tư tế | 120 | 80 | 9 | 5 | 12 | 6 | 5 | HP+14 MP+8 ATK+2 DEF+1 RES+1 DEX+1 Luck+0.5 |
| Cung thủ | 100 | 50 | 12 | 5 | 5 | 9 | 6 | HP+11 MP+5 ATK+3 DEF+1 RES+0.6 DEX+2 Luck+0.7 |
| Pháp sư | 85 | 90 | 14 | 3 | 15 | 7 | 5 | HP+9 MP+9 ATK+3.2 DEF+0.6 RES+1.2 DEX+1 Luck+0.5 |

## 2. Thứ tự lượt
- Mỗi vòng: xếp tất cả (đội + quái) theo DEX giảm dần; bằng DEX thì người chơi đi trước. Không ngẫu nhiên.

## 3. Sát thương (kiểu Arknights)
- Vật lý: `D = max(5% × A, A − DEF)`
- Phép: `D = max(5% × A, A × (1 − RES/100))`, RES bị chặn trong 0–90
- Luôn ít nhất 1. Quái có `phys_immune` (Linh hồn) nhận 0 sát thương vật lý.
- A = ATK × hệ số kỹ năng (đánh thường = 1.0).
- 🎲 **Chí mạng**: tỉ lệ = `min(50%, Luck × 1.5%)` → sát thương × 1.5.
- 🎲 **Né đòn**: tỉ lệ = `min(35%, DEX × 0.8%)` của bên bị đánh.
  - Chỉ áp dụng cho đánh thường (của đội và của quái). Kỹ năng strike luôn trúng.
- Khiên ảo (Khiêu Khích) hấp thụ trước, phần dư mới trừ HP.

## 4. Kỹ năng (giá trị = base + per × bậc)
| Class | Kỹ năng | Hiệu ứng |
|---|---|---|
| Hiệp sĩ | Khiêu Khích (cấp 1) | Quái đánh mình 3 lượt; khiên ảo = (12% + 1%×bậc) HP tối đa; RES × (1.3 + 0.03×bậc) |
| | Đập Khiên (cấp 8) | (180% + 10%×bậc) ATK vật lý |
| | Pháo Đài Bất Khuất (cấp 14) | DEF cả đội × (1.35 + 0.03×bậc), 3 lượt |
| Nữ tư tế | Ánh Sáng Chữa Lành (cấp 1) | Hồi (35% + 3%×bậc) HP tối đa cho người thấp máu nhất |
| | Mưa Thánh (cấp 8) | Cả đội hồi (7% + 0.5%×bậc) HP tối đa + 4 MP mỗi vòng, 3 vòng |
| | Phúc Lành (cấp 14) | Hồi (35% + 3%×bậc) HP tối đa cho cả đội |
| Cung thủ | Tập Trung (cấp 1) | ATK × (1.4 + 0.04×bậc), 3 lượt |
| | Mưa Tên (cấp 8) | (220% + 10%×bậc) ATK vật lý |
| | Ngắm Tử Thần (cấp 14) | ATK × (1.8 + 0.08×bậc), 4 lượt |
| Pháp sư | Cầu Lửa (cấp 1) | (180% + 10%×bậc) ATK phép |
| | Cầu Băng (cấp 8) | (120% + 6%×bậc) ATK phép; DEX quái × (0.6 − 0.02×bậc), 3 lượt |
| | Dây Leo (cấp 14) | (60% + 4%×bậc) ATK phép; DEF và RES quái × (0.65 − 0.02×bậc), 3 lượt |

- Hệ số debuff thấp nhất là 0.2.
- Nữ tư tế và Pháp sư đánh thường gây sát thương phép.

## 5. Quái
- Chỉ số quái = gốc × hệ số độ khó:

| Độ khó | HP | ATK/DEF/DEX/Luck | RES | Vàng | EXP |
|---|---|---|---|---|---|
| Tân thủ | ×1.0 | ×1.0 | +0 | ×1.0 | ×1.0 |
| Bình thường | ×1.5 | ×1.25 | +5 | ×1.6 | ×1.6 |
| Cựu binh | ×2.0 | ×1.5 | +10 | ×2.5 | ×3.75 |

- Luck quái (nếu không ghi) = DEX / 2.
- Theo số người trong đội (n): HP quái × (1 + 0.2×(n−1)). Boss: HP × (1 + 0.8×(n−1)) và ATK × (1 + 0.12×(n−1)).
- 🎲 **Số quái mỗi lần săn** (1 / 2 / 3), theo số người trong đội:

| Số người | 1 quái | 2 quái | 3 quái |
|---|---|---|---|
| 1 | 85% | 15% | 0% |
| 2 | 40% | 45% | 15% |
| 3 | 20% | 45% | 35% |

- 🎲 **Loại quái**: chọn theo `weight` của từng quái trong khu.
- 🎲 **Quái chọn ai để đánh**: ngẫu nhiên đều trong số người còn đứng. Nếu đang bị khiêu khích thì luôn đánh Hiệp sĩ.
- Đặc tính:
  - Độc: trúng đòn thì mỗi lượt mất 15% ATK quái, bỏ qua DEF/RES, kéo dài 3 lượt.
  - Hồi máu: đầu lượt quái hồi 3% HP tối đa.
  - Nổi điên: HP dưới 50% thì ATK × 1.3.
  - Tan biến: Linh hồn tự biến mất sau 3 lượt của nó và không cho EXP nếu tan biến.
  - Gây hiệu ứng xấu khi đánh thường trúng (2 lượt của người bị đánh, không cộng dồn): Choáng váng DEX ×0.6 (Dơi hang),
    Ám ảnh RES ×0.75 (Ma trơi, Phù thủy Morgra), Sợ hãi ATK ×0.8 (Bóng ma).
- Boss:
  - Cứ 4 lượt của boss thì lượt 3 lấy đà, lượt 4 tung đòn diện rộng 90% ATK lên mỗi người.
  - Khi HP dưới 30%: thêm 1 đòn diện rộng 130% (một lần mỗi trận).

## 6. Sau trận
- EXP: tổng EXP quái bị hạ, chia đều cho cả đội (làm tròn lên). Vàng: tổng vàng (không chia).
- 🎲 **Rớt đồ**: mỗi quái hạ được có tỉ lệ `min(70%, 10% + Luck trung bình đội × 1%)` rớt 1 món. Boss luôn rớt thêm 1 món.
  - Món nào: Bình máu 45, Bình mana 30, Thuốc ATK 12, Thuốc DEF 13 (tỉ trọng).
- Thanh mệt:
  - Mỗi trận +60 giây, mỗi bước đi không đánh nhau (sự kiện, rương) +30 giây; đồng hồ tự chạy về 0.
  - Đồng hồ chạm 300 giây (5 trận) thì phải chờ hết. Nghỉ chân −60 giây; sự kiện có thể ±60/120 giây.
- Cả đội gục: mất 10% vàng, khóa 30 phút ở lửa trại, tỉnh dậy với 30% HP.

## 7. Bỏ chạy
- 🎲 Tỉ lệ = DEX trung bình của người còn đứng (%). Gặp boss thì × 0.5. Chặn trong 10–90%.

## 8. Vật phẩm trong trận (không mất lượt)
- Bình máu / bình mana: hồi 40% tối đa.
- Cuộn hồi sinh: dậy với 30% HP.

## 9. Khác
- Đội có đủ 3 ô từ đầu; Pháp sư mở khi hạ Phù thủy Morgra.
- 🎲 Tên đồng đội khi chiêu mộ (ngẫu nhiên). Cấp đồng đội mới = cấp trưởng nhóm − 2 (ít nhất 1).
- Nghỉ nhà nghỉ: 5 vàng × tổng cấp của đội.
- Nâng trang bị: trả giá món mới trừ 75% giá món cũ.

## 10. Đi tiếp và sự kiện D20 🎯
- **Đi tiếp** → ngã ba 3 hướng (Trái/Giữa/Phải), 🎲 mỗi hướng một loại đường (không bao giờ cả 3 giống nhau).
- Chọn hướng → 🎯 1D20, tra bảng:

| Loại đường | Phục kích | Gặp quái | Sự kiện | Rương | Nghỉ chân |
|---|---|---|---|---|---|
| Dấu chân quái | 1 | 2–14 | 15–17 | 18–19 | 20 |
| Đường mòn | 1 | 2–10 | 11–15 | 16–18 | 19–20 |
| Ánh sáng lạ | 1 | 2–7 | 8–17 | 18–19 | 20 |

- Báo động (0–3, do sự kiện): ngưỡng phục kích = 1 + báo động; 10% × báo động tỉ trọng chuyển từ "1 quái" sang "3 quái".
- Phục kích: vòng 1 cả bầy quái đi trước. Ra tay trước: vòng 1 quái không được đi.
- Rương: vàng = 3 × đơn vị vàng + 🎲 1 bình (tỉ trọng như rớt đồ). Đơn vị vàng = vàng trung bình 1 quái của khu × hệ số vàng độ khó.
- Nghỉ chân: người còn đứng hồi 25% HP và mana tối đa.
- **Sự kiện**: 🎯 1D20 + điểm cộng phương án + thưởng/phạt đang chờ (−4..+4) ≥ DC → thành công. Tung 20 luôn thành công (+1 đơn vị vàng), tung 1 luôn thất bại (người làm −5% HP).
  - Lợi thế / bất lợi: tung 2 con lấy cao / thấp. Tỉ lệ hiện trong hộp sự kiện.
  - Chỉ hiện phương án của class đang trong đội và còn đứng; luôn có "Bỏ qua".
  - Mỗi hành trình (tới lần ghé Nhà nghỉ, hoặc khi cả đội gục): 🎲 mỗi khu chọn 2 loại sự kiện trong 6, gặp lại được.
  - Mất HP ngoài trận không làm gục (còn ít nhất 1). Mất mana tính theo % mana tối đa.
  - Hiệu ứng "trận kế tiếp" kéo dài 3 lượt của người nhận.

## Tóm tắt: chỗ đang phụ thuộc may rủi
1. 🎯 Đi tiếp ra gì (D20), sự kiện thành công hay không (D20); 🎲 loại đường ở ngã ba, sự kiện nào trong 2 loại.
1. Gặp mấy quái, quái gì.
2. Né đòn (DEX) – cả hai phía.
3. Chí mạng (Luck) – cả hai phía.
4. Quái nhắm ai.
5. Bỏ chạy thành công hay không.
6. Rớt đồ và rớt món gì.

Mọi thứ khác (sát thương gốc, hồi máu, thứ tự lượt, boss) đều cố định, không ngẫu nhiên.
Toàn bộ ngẫu nhiên đi qua `game/core/dice.py` (`dice.rng`, `dice.chance`), nên thay bằng xúc xắc chỉ cần sửa ở đó và ở chỗ gọi.
