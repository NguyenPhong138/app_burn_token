@echo off
REM Dong goi rpg.exe. Chay file nay trong thu muc game, can Python 3.10 tro len.
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --onefile --windowed --name rpg --paths . --add-data "assets;assets" main.py
echo.
echo Xong. File chay nam o thu muc dist\rpg.exe
pause
