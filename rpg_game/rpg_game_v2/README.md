# rpg.exe (bản 2)

RPG fantasy chơi theo đội 1-3 người, bấm nút thay vì gõ lệnh, có khung cảnh pixel 8-bit nhìn từ trên xuống. Viết bằng Python + PySide6.

## Chạy game
1. Cài Python 3.10 trở lên (tick "Add Python to PATH" khi cài).
2. Mở terminal trong thư mục này:
   ```
   pip install -r requirements.txt
   python main.py
   ```
Đóng gói thành `dist\rpg.exe`: chạy `build_exe.bat`.

## Cấu trúc thư mục
```
main.py                  chạy game
game/                    phần không dính giao diện
  config/                MỌI CON SỐ CÂN BẰNG, chia theo chủ đề
    balance.py           thời gian chờ, thanh mệt, party, công thức sát thương, boss, đặc tính quái, Luck/DEX
    classes.py           class, kỹ năng, màu nhân vật pixel, tên ngẫu nhiên cho đồng đội
    areas.py             khu vực, quái, boss, độ khó
    gear.py              trang bị (theo class), vật phẩm
    ui.py                tốc độ hoạt cảnh
    explore.py           Đi tiếp: ngã ba 3 hướng, bảng D20, rương, nghỉ chân, báo động, quái gây hiệu ứng xấu
    events.py            24 sự kiện D20 (6 mỗi khu)
  core/                  luật chơi
    stats.py             chỉ số thành viên, trang bị, kỹ năng, khóa thời gian
    combat.py            trận đánh nhiều người, lượt theo DEX, boss, đặc tính quái
    party.py             đội hình, chiêu mộ, đổi người
    town.py              cửa hàng, nâng cấp đồ, nhà nghỉ, cộng điểm, khu vực
    ai.py                tự chọn hành động (nút Tự động, bot)
    explore.py           Đi tiếp, tung D20, sự kiện, hiệu ứng chờ trận kế
    commands.py          exec_command(state, "lệnh"), dùng cho nút bấm, bot và test
    state.py             state mới, nâng cấp save cũ
    events.py, dice.py   sự kiện cho hoạt cảnh; ngẫu nhiên và đồng hồ
  storage.py             lưu/tải 5 slot
ui/                      giao diện PySide6
  main_window.py         cửa sổ chính, điều phối nút bấm, hoạt cảnh, Tự động đánh
  action_bar.py          thanh nút dưới + cột nút thị trấn bên phải nhật ký
  side_panel.py          thanh trái: thẻ thành viên, chỉ số, nút +, nâng kỹ năng
  right_panel.py         thanh phải: thứ tự lượt, quái, thanh mệt
  dialogs/               slot, tạo nhân vật, nhà nghỉ, cửa hàng, khu vực, cắt avatar, sự kiện
  scene/
    assets.py            đọc sprite PNG trong assets/
    sprites.py           ô bản đồ và đường đi (vẽ bằng code), hình lưới dự phòng
    scene_view.py        khung cảnh và hoạt cảnh
art/sheet.png            bảng vẽ gốc của bạn
assets/                  sprite 32px tạo từ bảng vẽ: hero/, mon/, boss/, deco/, extra/ (chưa dùng)
tools/
  import_sprites.py      cắt bộ ảnh mới trong thư mục ../Sprite (nhân vật 8 khung, quái nhiều tư thế) vào assets/
  import_sheet.py        cắt bảng vẽ cũ art/sheet.png (đồ trang trí vẫn lấy từ đây)
  draw_extras.py         vẽ các hình không có trong bảng vẽ (Thằn lằn độc)
  sim.py                 bot tự chơi để kiểm tra cân bằng
  sprite_sheet.py        xuất toàn bộ sprite và ô bản đồ ra PNG để xem
tests/                   python tests/run_all.py
docs/CONG_THUC.md        mọi công thức đang dùng
```
Muốn đổi số liệu thì chỉ sửa `game/config/`. Muốn đổi hình thì sửa bảng vẽ rồi chạy `tools/import_sheet.py` (xem phần Hình vẽ).

## Hình vẽ
- Bộ ảnh mới nằm ở thư mục `Sprite` cạnh thư mục game. Sửa ảnh xong chạy `python tools/import_sprites.py` (cần `pip install pillow numpy scipy`, game chạy không cần).
  Nhân vật: 8 khung một hàng (1-2 mặt trước, 3-4 sau lưng, 5-6 sang trái, 7-8 sang phải), số khung ghi ở `assets/hero/frames.json`.
  Quái: hình đứng, hình tấn công (dùng khi quái lao tới), quái hình người có thêm vận sức (khi boss lấy đà) và chí mạng (khi tung đòn diện rộng).
  `Bổ sung.png`: đánh thường và kỹ năng của 4 nhân vật (3 khung), Thằn lằn độc, Bộ xương, Phù thủy (đứng, tấn công, vận sức, tuyệt chiêu).
  Các khung một động tác được căn theo tâm thân và chân, hiệu ứng (mũi tên, nhát chém, hào quang) lấn ra ngoài khung đứng.
- Nhân vật, quái và đồ trang trí là ảnh PNG 32px trong `assets/`, cắt từ `art/sheet.png` (bảng vẽ của bạn).
  Nhân vật cao khoảng 32 px (Pháp sư có mũ cao hơn), ô bản đồ vẫn 16 px nên nhân vật cao 2 ô. Khung cảnh 20 x 11 ô.
- Thứ tự 10 khung mỗi hàng nhân vật: 1-2 mặt trước, 3-4 sau lưng, 5 bỏ, 6-7 đi sang trái, 8-10 đi sang phải.
- Phù thủy Morgra: xuất hiện (đầu trận), đứng chờ, tấn công, vận sức (khi lấy đà), tuyệt chiêu (đòn diện rộng).
  Các boss khác dùng một hình và được phóng to 1.5 lần.
- Vẽ lại: giữ bố cục bảng vẽ, sửa ảnh, chạy `python tools/import_sheet.py` (cần `pip install pillow`). Đổi bố cục thì sửa toạ độ trong `BOXES` / `HEROES` ở đầu file đó.
  Thằn lằn độc không có trong bảng vẽ nên được vẽ riêng ở `tools/draw_extras.py`.
- Thêm quái mới: đặt ảnh vào `assets/mon/<tên>.png` (quay mặt sang trái), rồi thêm quái vào `game/config/areas.py` với `"sprite": "<tên>"`.
- Đường đi được vẽ bằng code trong `ui/scene/sprites.py` (`_forest`, `_cave`, `_swamp`, `_manor`): đường đất viền cỏ, đá cuội, cầu ván qua nước, thảm đỏ viền vàng.
- Thiếu file PNG nào thì game dùng hình lưới cũ thay vào, không bị lỗi.

## Cách chơi
- **Đi tiếp** (H): cả đội tới ngã ba 3 hướng, mỗi hướng có biển báo loại đường. Chọn hướng (1/2/3) rồi tung **D20**:

  | Loại đường | Gặp quái | Sự kiện | Rương | Nghỉ chân |
  |---|---|---|---|---|
  | Dấu chân quái | 2-14 | 15-17 | 18-19 | 20 |
  | Đường mòn | 2-10 | 11-15 | 16-18 | 19-20 |
  | Ánh sáng lạ | 2-7 | 8-17 | 18-19 | 20 |

  Tung ra **1** là bị phục kích (quái đi trước cả vòng đầu); mỗi mức **báo động** nới ngưỡng này thêm 1 và làm hay gặp 3 quái hơn.
  Rương: 3 lần vàng trung bình một con quái + 1 bình. Nghỉ chân: hồi 25% HP và mana, giảm thanh mệt 1 phút.
- **Sự kiện**: chọn ai trong đội ra tay, tung D20 + điểm cộng của người đó, bằng hoặc vượt DC là thành công (tung 20 luôn được, 1 luôn hỏng).
  Hộp sự kiện hiện tỉ lệ thành công và được / mất của từng phương án. Có thể **Bỏ qua** hoặc **Để sau** (bấm **Sự kiện đang chờ** (E) để mở lại).
  Mỗi **hành trình** (tới lần ghé Nhà nghỉ kế tiếp, hoặc khi cả đội gục) mỗi khu chỉ có 2 loại sự kiện, gặp lại được.
  Kết quả có thể để lại hiệu ứng cho **trận kế tiếp** (ra tay trước, bị phục kích, tăng/giảm chỉ số, nhiễm độc nhẹ) hoặc **lần thử thách kế tiếp** (±2, lợi thế, bất lợi).
- **Đánh boss** (B): boss đánh một mình.
- Đầu mỗi vòng, ai DEX cao đi trước. Tới lượt ai thì người đó có vòng sáng dưới chân, bấm hành động cho người đó:
  **Tấn công** (A), kỹ năng (1/2/3), **Bình máu** (F) / **Bình mana** (G) / **Hồi sinh** (V) không mất lượt, **Bỏ chạy** (R).
- **Bấm vào quái** trên khung cảnh (hoặc thẻ quái ở thanh phải) để chọn mục tiêu.
- **Tự động** (T): mở ở từng khu sau khi hạ boss khu đó; máy tự chọn hành động cho cả đội.
- Cột bên phải nhật ký: **Nhà nghỉ** (N), **Cửa hàng** (S), **Khu vực** (M), **Cách chơi**.
- Thanh trái: bấm vào thẻ thành viên để xem chi tiết, bấm **+** để cộng điểm, **Nâng** để nâng kỹ năng (2 điểm).

## Đội hình (Nhà nghỉ)
- Đủ 3 ô ngay từ đầu. Mỗi class một người, nhân vật chính không rời đội. Pháp sư mở khi hạ Phù thủy Morgra.
- Chiêu mộ: người mới có cấp = cấp nhân vật chính - 2, tên ngẫu nhiên, trang bị kém nhân vật chính một bậc.
- Cho người vào ô trống: không mất gì. **Cho nghỉ hoặc đổi người: xong phải chờ 1 ngày** mới đổi tiếp. Người nghỉ giữ nguyên cấp và trang bị.
- **Nghỉ qua đêm** (5 vàng x tổng cấp của đội): hồi đầy HP/mana, ai gục cũng đứng dậy, bắt đầu hành trình mới. Cả đội đang đầy sức thì ghé miễn phí, chỉ làm mới hành trình.
- EXP mỗi trận chia đều cho các thành viên. Độ khó Cựu binh cho EXP gấp 1.5 lần mức thưởng thường.
- Quái mạnh lên theo số người trong đội (xem `PARTY_SCALE` trong `balance.py`), boss tăng nhiều nhất.

## Class
| Class | Vai trò | Kỹ năng |
|---|---|---|
| Hiệp sĩ | Đỡ đòn, vật lý | Khiêu Khích (ép quái đánh mình 3 lượt, khiên ảo 12% HP, RES tăng) · Đập Khiên · Pháo Đài Bất Khuất (DEF cả đội) |
| Nữ tư tế | Hồi máu, phép | Ánh Sáng Chữa Lành (người thấp máu nhất) · Mưa Thánh (cả đội hồi 7% HP và 4 mana mỗi lượt, 3 lượt) · Phúc Lành (hồi cả đội) |
| Cung thủ | Sát thương vật lý, DEX cao | Tập Trung · Mưa Tên · Ngắm Tử Thần |
| Pháp sư | Sát thương phép, máu giấy | Cầu Lửa · Cầu Băng (giảm DEX, quái đi sau) · Dây Leo (giảm DEF và RES). Mở khi hạ Phù thủy Morgra |

## Sát thương (kiểu Arknights)
- **Vật lý**: `D = max(5% ATK, ATK − DEF)`. **Phép**: `D = max(5% ATK, ATK × (1 − RES/100))`, RES tối đa 90.
- Tư tế và Pháp sư đánh thường bằng phép. Ma trơi, Bóng ma, Linh hồn, Phù thủy Morgra đánh phép.

## Boss và đặc tính quái
- Boss **lấy đà** một lượt (có báo trước, quái nhấp nháy vàng), lượt sau tung **đòn diện rộng** trúng cả đội. Cứ 4 lượt một lần.
  Còn dưới 30% HP: dồn lực tung thêm một đòn diện rộng mạnh hơn (một lần mỗi trận). Lượt lấy đà là lúc khiêu khích, tăng DEF hoặc hồi máu trước.
- **Độc**: đòn trúng gây độc 3 lượt. **Hồi máu**: quái tự hồi 3% HP mỗi lượt. **Nổi điên**: còn nửa máu thì ATK x1.3.
- **Linh hồn** (Dinh Thự Ma Ám): miễn nhiễm hoàn toàn sát thương vật lý, tự tan biến sau 3 lượt, hạ được thì cho rất nhiều EXP.
- Quái gây hiệu ứng xấu khi đánh thường trúng (2 lượt): **Choáng váng** DEX -40% (Dơi hang), **Ám ảnh** RES -25% (Ma trơi, Phù thủy Morgra), **Sợ hãi** ATK -20% (Bóng ma).

## Khu vực
1. Rừng Sương Mù (thêm **Slime xanh**, tự hồi máu) · 2. Hang Đá Orc · 3. Đầm Lầy Tử Khí · 4. **Dinh Thự Ma Ám** (Bộ xương, Xác ướp, Bóng ma, Linh hồn; boss Zombie Orc).

## Thời gian chờ
- **Thanh mệt**: mỗi trận cộng 1 phút, mỗi bước đi không đánh nhau (sự kiện, rương) cộng 30 giây; đồng hồ tự chạy về 0 theo giờ thật.
  Đồng hồ chạm 5 phút thì phải nghỉ tới khi nó về 0. Chơi chậm thì không bao giờ bị chặn. Một số sự kiện cộng hoặc trừ thanh mệt.
- **Cả đội gục**: mất 10% vàng, cả đội ngồi quanh **lửa trại** 30 phút rồi dậy với 30% HP. Một người gục thì nằm tới hết trận (trừ khi có **Cuộn hồi sinh**).
- Thời gian tính theo giờ thật, đóng game mở lại vẫn đếm tiếp.

## Cửa hàng
- Bán vật phẩm: bình máu, bình mana, thuốc ATK/DEF (cả đội, 3 trận), **Cuộn hồi sinh** (chỉ dùng trong trận).
- Không bán vũ khí và giáp nữa: mỗi thành viên một cột, bấm **Nâng cấp** để lên bậc kế tiếp (giá = món mới − 75% món cũ).
- Mỗi class có bộ đồ riêng; giày của Hiệp sĩ là ủng nặng (HP + DEF), giày của người khác cho DEX + DEF.

## Slot lưu
- 5 slot, tự lưu sau mỗi hành động. Nếu không ghi được (ổ đầy, không có quyền) thì game báo trong nhật ký.
- File ở `C:\Users\<tên>\.rpg_exe2\`, tách riêng với bản 1 (`.rpg_exe`). Lần đầu mở, slot nào còn trống được chép từ bản 1 sang.
- Save cũ (một nhân vật) tự thành đội 1 người. Nếu đã hạ Morgra ở bản cũ thì mở luôn khu 4 và Pháp sư. Trận đang dở trong save cũ được kết thúc.
- Avatar: bấm vào ô avatar ở thanh trái. Avatar thuộc nhân vật chính; đồng đội hiện hình pixel.

## Kiểm tra
- `python tests/run_all.py`: kiểm thử luật chơi, lưu slot, khung cắt avatar.
- `python tools/sim.py --many 20`: bot chơi 20 lần cho mỗi class chính (có chiêu mộ đồng đội). Thêm `--solo` để đi một mình.
- Thử nhanh: `TIME_SCALE = 0` trong `game/config/balance.py` tắt mọi thời gian chờ, `ANIM_SPEED = 2` trong `game/config/ui.py` cho hoạt cảnh nhanh gấp đôi.
