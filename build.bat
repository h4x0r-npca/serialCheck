@echo off
echo ======================================
echo  SerialCheck EXE Build (Python 3.8-32)
echo ======================================
echo.
echo [1/3] Installing pyserial (Python 3.8-32)...
py -3.8-32 -m pip install pyserial==3.5

echo.
echo [2/3] Installing PyInstaller (Python 3.8-32)...
py -3.8-32 -m pip install pyinstaller==4.10

echo.
echo [3/3] Building EXE with Python 3.8-32...
py -3.8-32 -m PyInstaller --onefile --windowed --name SerialCheck main.py

echo.
echo ======================================
echo  Done! Check dist\SerialCheck.exe
echo ======================================
pause
