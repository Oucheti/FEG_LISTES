@echo off
REM Crée GestionExamens.exe dans le dossier dist\
pip install -r requirements.txt
pyinstaller --noconsole --onefile --name GestionExamens --collect-all arabic_reshaper main.py
echo.
echo Terminé : dist\GestionExamens.exe
pause
