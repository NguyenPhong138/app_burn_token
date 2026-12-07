# rpg.exe

RPG fantasy điều khiển bằng lệnh, chơi một mình. Viết bằng Python + PySide6.

## Chạy game
1. Cài Python 3.10 trở lên (tick "Add Python to PATH" khi cài).
2. Mở terminal trong thư mục này và chạy:
   ```
   pip install -r requirements.txt
   python main.py
   ```

## Đóng gói thành rpg.exe
Chạy `build_exe.bat` (Windows). File ra nằm ở `dist\rpg.exe`.

## Lệnh
Gõ có hoặc không có chữ `rpg`.

| Lệnh | Tác dụng |
|---|---|
| `hunt` | Săn quái ngẫu nhiên ở khu và độ khó đang chọn |
| `boss` | Đánh boss của khu đang ở |
| `area [khu] [độ khó]` | Xem hoặc đổi nơi farm. `rpg area 2 3` là khu 2, độ khó 3 |
| `shop` / `buy <mã> [sl]` | Xem cửa hàng, mua đồ (`buy w1`, `buy hp 3`) |
| `use <hp\|mp\|atk\|def>` | Dùng vật phẩm ngoài trận |
| `rest` | Nghỉ quán trọ, hồi đầy HP/MP (tốn vàng) |
| `add <chỉ số> [n]` | Cộng điểm kỹ năng vào atk, def, dex, luck (+1/điểm) hoặc hp, mp (+10/điểm) |
| `upgrade <1-3>` | Nâng kỹ năng, 2 điểm mỗi lần |
| `slot` | Mở màn hình chọn slot (cũng có nút Đổi slot trên thanh tiêu đề) |
| `reset` | Xóa nhân vật (gõ hai lần để xác nhận) |
| Trong trận: `atk` | Tấn công thường |
| Trong trận: `skill [1-3]` | Dùng kỹ năng (tốn mana) |
| Trong trận: `item hp\|mp` | Dùng bình máu/mana, không mất lượt |
| Trong trận: `esc` | Trốn khỏi trận, tỉ lệ theo Luck |

## Luật
- 3 khu, 3 độ khó (Tân thủ, Bình thường, Cựu binh). Hạ boss khu N mở khu N+1 và mở độ khó kế tiếp của khu N.
- Trang bị bậc 1-3 mở theo khu. Bậc 4 mở khi hạ boss độ khó Bình thường, bậc 5 khi hạ boss độ khó Cựu binh. Nâng cấp trang bị được hoàn 75% giá món cũ.
- Mỗi lần lên cấp nhận 1 điểm kỹ năng. Mỗi class có 3 kỹ năng, mở ở cấp 1, 10 và 20, mỗi kỹ năng nâng tối đa 10 lần.
- DEX: tỉ lệ né đòn và thứ tự đi trước (chốt từ đầu trận). Luck: tỉ lệ chí mạng, tỉ lệ rớt vật phẩm và tỉ lệ trốn thoát.
- Bình máu/mana dùng trong trận không mất lượt. Thuốc tăng ATK/DEF phải dùng ngoài trận, có hiệu lực 3 trận tiếp theo.
- Cứ 5 trận (hunt, boss hoặc trốn) phải nghỉ 5 phút. Chết thì mất 10% vàng và bị khóa hunt/boss 30 phút. Trong lúc khóa vẫn dùng được shop, buy, use, rest, area, add, upgrade.
- Thời gian chờ tính theo giờ thật, đóng game mở lại vẫn tiếp tục đếm.

## Chỉnh số liệu
Mọi con số (chỉ số class, kỹ năng, quái, giá, độ khó, Luck, thời gian chờ) nằm trong `config.py`. Muốn thử nhanh, đặt `TIME_SCALE = 0.1` (chờ ngắn gấp 10 lần) hoặc `0` (tắt hẳn thời gian chờ). Sửa xong chạy lại `python main.py`; với bản exe thì build lại.

## Slot lưu
- Có 5 slot. Mở game là hiện màn hình chọn slot, mỗi ô cho biết nhân vật, class, cấp, khu vực. Ô trống bấm Tạo mới. Xóa slot phải bấm hai lần.
- Tiến trình tự lưu vào slot đang chơi sau mỗi lệnh, không có nút Lưu. Đổi slot giữa chừng cũng không mất gì.
- Thời gian chờ (nghỉ sau 5 trận, khóa khi chết) tính riêng từng slot.
- File nằm ở `~/.rpg_exe/` (Windows: `C:\Users\<tên>\.rpg_exe\`): `slot1.json` đến `slot5.json`, kèm `.bak` là bản sao lưu lần ghi trước. File chính hỏng thì game tự đọc `.bak`.
- Save của bản trước (`save.json`) tự thành slot 1 nếu slot 1 còn trống, và được tặng điểm kỹ năng bù.

## Avatar
- Mỗi slot có một avatar riêng. Bấm vào ô avatar ở đầu thanh trái, chọn ảnh (jpg, jpeg, png, bmp, webp, gif), rồi cắt.
- Hộp cắt có khung vuông cố định: kéo để di chuyển khung, lăn chuột hoặc kéo thanh trượt để đổi cỡ, có ô xem trước. Ảnh lưu thành PNG 256x256.
- Chưa có ảnh thì hiện chữ cái đầu của tên nhân vật trên nền màu theo class. Avatar cũng hiện trên các ô ở màn hình chọn slot.
- Ảnh nằm ở `~/.rpg_exe/avatars/slotN.png`, xóa slot thì xóa luôn avatar của slot đó.

## Nhịp lệnh
Lệnh đổi trạng thái (hunt, atk, skill, buy...) được GM trả lời sau 0.5-1 giây, gõ dồn thì xếp hàng (tối đa 5 lệnh). Lệnh xem thông tin (`help`, `shop`, `area`, `slot`) và bước tạo nhân vật trả lời ngay. Đổi hoặc tắt trong `config.py` (`COMMAND_DELAY`, `INSTANT_COMMANDS`).

## Kiểm thử
- `python test_engine.py`: kiểm tra logic game.
- `python test_storage.py`: kiểm tra lưu, tải, xóa, sao lưu slot.
- `python test_avatar.py`: kiểm tra khung cắt avatar luôn nằm trong ảnh.
- `python sim.py`: bot tự chơi từ đầu đến hết, in ra số trận cần farm cho từng class để cân bằng.
