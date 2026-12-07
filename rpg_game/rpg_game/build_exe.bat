@echo off
REM Đóng gói rpg.exe. Chạy file này trong thư mục game, cần đã cài Python 3.10 trở lên.
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --onefile --windowed --name rpg main.py
echo.
echo Xong. File chay nam o thu muc dist\rpg.exe
pause
