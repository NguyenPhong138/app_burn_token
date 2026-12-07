# CHESS DUNGEON — EXPEDITION V3.2

## Chạy game
- **Chạy nhanh (một file):** mở `all_in_one.html` bằng Chrome hoặc Edge. Không cần mạng, ảnh đã được nhúng sẵn.
- **Chỉnh sửa mã:** `index.html` + `style.css` + `game.js` cùng thư mục, cùng với thư mục `pieces-png/`. Đây là JavaScript thuần, không cần npm.
- **Sau khi sửa mã, build lại file một tệp:** chạy `python build_all_in_one.py` trong thư mục `Chess`. Script gộp ba file trên và nhúng ảnh trong `pieces-png/` vào `all_in_one.html`.
- **Kiểm tra logic:** chưa có bộ test đi kèm trong thư mục. Logic đã được kiểm thử bằng script mô phỏng ván đấu (xem mục Kiểm thử bên dưới).

## Ý tưởng cốt lõi
Chess Dungeon là game cờ vua roguelike, xây dựng bộ sưu tập **form biến hình** qua các trận đấu với máy. Người chơi cầm quân Trắng, máy cầm quân Đen. Bản hiện tại chơi offline một người với máy.

## Luồng dungeon
1. Khởi đầu chưa có form. Chọn **Boss** hoặc **Core** để đấu.
2. **Boss**: số quân địch mang form bằng số form đang sở hữu. Thắng nhận **1 form** trong **3 form ngẫu nhiên**.
3. **Core**: số quân địch mang form bằng số form **+ 2**. Thắng được chọn **2 form** trong **3 form ngẫu nhiên**.
4. Giới hạn: `secondking` tối đa 1 lần, `emperor` tối đa 1 lần, các form khác tối đa 2 lần.
5. Dungeon kết thúc khi **thua**, **hòa**, hoặc đạt **6 form**. Sau đó xuất đội hình JSON.
6. Mỗi trận bắt đầu từ **bố cục đang chọn** (mặc định là bố cục chuẩn), rồi gắn form đã sưu tầm lên quân Trắng và form ngẫu nhiên lên quân Đen.

## Thắng, hòa
- **Thắng:** chiếu hết đối thủ, hoặc bắt Vua/Hoàng đế đối thủ (trường hợp này chỉ xảy ra qua hiệu ứng nổ của Gargoyle hoặc tình huống đặc biệt, vì nước đi làm Vua bị chiếu đã bị chặn).
- **Thua:** bị chiếu hết, hoặc bắt Vua/Hoàng đế của mình.
- **Hòa:** (a) bế tắc (không còn nước đi hợp lệ nhưng không bị chiếu), hoặc (b) **50 nước không ăn quân và không đi Tốt**. Cả hai đều kết thúc dungeon, không tính là thắng.

## Danh sách form
| Quân gốc | ID | Tên | Luật |
|---|---|---|---|
| Tốt | `warrior` | Chiến binh | Đủ 5 bước: chọn Mã, Tượng hoặc Xe. |
| Tốt | `secondking` | Vua thứ hai | Tới hàng cuối: thu phục một quân địch. Đi như Vua. Bị bắt không thua trận. Khi Vua thứ hai chết, quân liên kết cũng chết. |
| Xe | `cannon` | Pháo | Đi theo hàng/cột/chéo. Bắt bằng cách nhảy qua đúng một quân chắn. |
| Xe | `fortress` | Pháo Đài | Không thể bị bắt, không thể bắt quân. Đi như Xe nhưng chỉ đến ô trống. |
| Tượng | `priest` | Mục sư | Cứ 3 nước đi của chính nó hồi sinh 1 quân đồng minh đã chết vào ô trống lân cận, tối đa 2 lần. |
| Tượng | `gargoyle` | Gargoyle | Đi chéo đúng 2 ô, không nhảy qua quân giữa. Sau khi đi, bắt địch trong 8 ô quanh điểm đến (trừ Pháo Đài). |
| Mã | `flex` | Kỵ sĩ biến ảo | Các kiểu nhảy (1,1), (1,2), (1,3), (2,3) và đối xứng. |
| Mã | `charger` | Kỵ sĩ xung kích | Đi thẳng tối đa 4 ô, xuyên đồng minh và bắt địch dọc đường. |
| Hậu | `emperor` | Hoàng đế | **Hợp nhất vào Vua cùng bên khi bắt đầu trận.** Vua sau đó đi như Hậu và nhảy như Mã. Mỗi bên tối đa 1 Hoàng đế, và bên đó không còn Hậu. |
| Hậu | `summoner` | Nữ hoàng triệu hồi | Sau mỗi 2 quân bắt được, triệu hồi 1 Tốt cơ bản vào ô trống lân cận. Tốt cơ bản chỉ tiến 1 ô, không phong cấp. |

**Phong cấp Tốt:** Tốt không có form khi tới hàng cuối sẽ thành Hậu (luật cờ vua). Tốt có form Vua thứ hai sẽ thành Vua thứ hai và thu phục một quân địch.

**Nhập thành:** chỉ khi Vua và Xe chưa đi, và Vua không bị chiếu hoặc đi qua ô bị chiếu.

## Bố cục khởi đầu (Preset)
- Mục **Bố cục khởi đầu (Preset)** nằm ở cột phải. Chọn bố cục từ danh sách, rồi bấm **Đấu Boss** hoặc **Đấu Core**.
- **Tạo / sửa bố cục:** mở trình chỉnh. Chọn quân ở bảng bên dưới, bấm ô trên bàn để đặt. Chọn "Xóa" rồi bấm ô để bỏ quân. Bấm **Lưu & dùng** để lưu. Bố cục chỉ được lưu khi hợp lệ.
- Lưu trong trình duyệt (localStorage). Có thể **Xuất preset** ra JSON để gửi cho bạn bè hoặc lưu lại.

**Đặt form lên quân:** trong trình chỉnh, bấm một form ở khu **Gắn form** rồi bấm quân trên bàn để gắn. Bấm "Bỏ form" để gỡ. Form chỉ gắn được lên đúng loại quân gốc (ví dụ Pháo lên Xe, Kỵ sĩ xung kích lên Mã).
- Khi đấu, form đặt sẵn trên quân Trắng **chỉ được giữ nếu bạn đã sở hữu** form đó. Form chưa sở hữu bị bỏ và game có thông báo.
- Form còn lại trong đội hình (chưa đặt sẵn) vẫn được gắn ngẫu nhiên lên quân Trắng chưa có form, như trước.
- Quân Đen: giữ form đặt sẵn, rồi thêm ngẫu nhiên cho đủ số lượng Boss/Core.

**Luật kiểm tra bố cục:**
1. Mỗi bên đúng 1 Vua.
2. Tốt tối đa 8 con và không đứng trên hàng cuối (hàng 1 với Trắng, hàng 8 với Đen).
3. Quân vượt số chuẩn (ví dụ Hậu thứ hai) chỉ hợp lệ khi có Tốt đã phong cấp, nên **Tốt + quân vượt ≤ 8**.
4. Hai Vua không đứng kề nhau.
5. Đen không bị chiếu, vì Trắng đi trước.
6. Form gắn đúng loại quân gốc, và không vượt giới hạn (ví dụ tối đa 1 Vua thứ hai, 1 Hoàng đế mỗi bên).

Quân ở ô xuất phát chuẩn (hàng 2 và 7, hàng 1 và 8) được coi là chưa đi, nên còn quyền nhập thành nếu đúng vị trí.

## Đội hình JSON (xuất/nhập)
**Phiên bản 3** (`chess-dungeon-lineup`, dùng để xuất và nhập đội hình):
```json
{
  "format": "chess-dungeon-lineup",
  "version": 3,
  "rules": "dungeon-boss-core-v3",
  "exportedAt": "2026-10-26T08:00:00.000Z",
  "completed": false,
  "wins": 3,
  "forms": [
    {"slot": 1, "id": "gargoyle", "base": "b", "name": "Gargoyle"}
  ],
  "preset": {
    "name": "Bố cục chuẩn",
    "pieces": [{"sq": "e1", "c": "w", "t": "k"}, {"sq": "e8", "c": "b", "t": "k"}]
  },
  "signature": null
}
```
- `preset.pieces`: vị trí các quân khởi đầu, dùng ô đại số (`a1`–`h8`), `c` là bên (`w`/`b`), `t` là loại quân (`p r n b q k`). Quân có form thì thêm trường `form` (ví dụ `{"sq": "a1", "c": "w", "t": "r", "form": "cannon"}`). Đây là nền để PvP: hai bên dùng cùng bố cục hoặc mỗi bên gửi bố cục của mình.
- `signature`: để trống. Dùng khi có máy chủ PvP để ký hoặc xác thực đội hình.

**Preset riêng** (`chess-dungeon-preset`, phiên bản 1): gồm `name` và `pieces`.

Game vẫn nhập được file **phiên bản 2** (`chess-dungeon-forms`) cũ.

## Cấu trúc mã nguồn
- `index.html`: bố cục trang, bảng cờ, Boss/Core, khu Preset, trình chỉnh bố cục, nhật ký.
- `style.css`: bố cục responsive. Bàn cờ CSS grid 8×8.
- `game.js`: trạng thái dungeon, form, luật đi, kiểm tra chiếu, AI, bố cục/preset, JSON.
- `pieces-png/`: ảnh quân cờ. Tên file theo quy ước `white-*.png`, `black-*.png`, và tên form (`cannon-white.png`, `2ndking-black.png`, ...).
- `build_all_in_one.py`: script gộp thành `all_in_one.html`.
- `all_in_one.html`: bản một file, được tạo ra từ các file trên.
- `boards-png/`: ảnh các hình bàn cờ khác (không chuẩn 8×8). Hiện chưa dùng trong game.

## Giới hạn hiện tại
- **Ảnh Gargoyle** chưa có. Gargoyle đang dùng ảnh Tượng đen/trắng. Thêm ảnh tại `pieces-png/gargoyle-*.png` rồi thêm một dòng vào `ART_FORM` trong `game.js` để dùng.
- **Ảnh chưa dùng:** `white-augn*`, `black-augn*`, `white-grassh`, `*-rknight`, `crown`.
- **Engine chưa đầy đủ luật FIDE:** chưa có nước đi Tốt bắt qua đường, luật lặp nước (3 lần), và hiệu ứng nổ của Gargoyle/Kỵ sĩ xung kích không được mô phỏng trước khi kiểm tra chiếu.
- **AI còn đơn giản:** bot chọn nước theo điểm ăn quân và ngẫu nhiên. Hiện chưa biết đuổi Vua.
- **PvP qua mạng:** chưa có. Đội hình và bố cục đã xuất được JSON để chuẩn bị cho việc này. Khi làm PvP, máy chủ phải là nguồn sự thật và kiểm tra lại đội hình và nước đi, không tin dữ liệu từ client.
- **Chưa tách module:** `game.js` vẫn là một tệp. Có thể tách engine luật, AI và giao diện thành các module riêng khi cần viết unit test.

## Kiểm thử
Logic đã được kiểm thử bằng script Node mô phỏng DOM (không nằm trong thư mục này):
- Bố cục chuẩn hợp lệ; các bố cục sai bị từ chối (hai Vua, Tốt hàng cuối, Vua kề nhau, bị chiếu, 9 Tốt, 8 Tốt + 2 Hậu, trùng ô).
- Hoàng đế được hợp nhất ở cả hai bên; không còn Hậu Hoàng đế trên bàn.
- Hơn 400 ván ngẫu nhiên với đủ 10 form: không có nước đi bất hợp lệ, không có Vua bị để chiếu, không bị treo.
- Xuất/nhập JSON v3 và đọc được v2; không nhân đôi preset khi nhập.
- Mọi tổ hợp form × bên đều trỏ tới file ảnh có thật.
