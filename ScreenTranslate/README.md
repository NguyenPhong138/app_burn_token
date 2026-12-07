# ScreenTranslate

Dịch chữ tiếng Anh trong ảnh chụp màn hình sang tiếng Việt, thay cho việc mở Google Translate trên trình duyệt.

1. Trong game, bấm **Win+Shift+S** (công cụ chụp có sẵn của Windows) và chọn vùng cần dịch.
2. Chuyển sang cửa sổ app, bấm **Ctrl+V**.
3. App hiện lại ảnh với chữ Việt đè đúng chỗ chữ Anh, bên dưới là danh sách các dòng Anh → Việt để copy.

- OCR: RapidOCR (offline). Dịch: Google Translate (cần mạng, chữ trong ảnh được gửi lên Google).
- App **cố ý không** chụp màn hình, không bắt phím toàn cục và không phủ cửa sổ lên game.
  Lý do: anti-cheat ACE của Wuthering Waves có thể coi các việc đó là tool bên thứ ba.
  App chỉ đọc ảnh trong clipboard khi bạn bấm Ctrl+V.

## Chạy
```powershell
.venv\Scripts\python.exe main.py
.venv\Scripts\python.exe test_main.py --online   # tự kiểm tra
```
Cài lại venv: `py -3.13 -m venv .venv; .venv\Scripts\pip install PySide6 rapidocr onnxruntime`

Lần dịch đầu tiên chậm vài giây vì phải nạp model OCR.
