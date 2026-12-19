@echo off
rem Copies the Raspberry Pi files onto the SD card AFTER Raspberry Pi OS has been written to it.
rem Usage: double-click (uses drive F:) or:  copy_to_sd.bat G
setlocal
set D=%1
if "%D%"=="" set D=F
if not exist "%D%:\config.txt" (
    echo %D%: does not look like a Raspberry Pi OS boot partition ^(no config.txt^).
    echo Write Raspberry Pi OS to the card with Raspberry Pi Imager first, then re-insert the card.
    pause
    exit /b 1
)
cd /d "%~dp0"
if not exist "%D%:\aqua_pi" mkdir "%D%:\aqua_pi"
for %%f in (pi_camera_client.py config.ini install.sh aqua-camera.service SETUP_GUIDE.md) do copy /y "%%f" "%D%:\aqua_pi\" >nul && echo copied %%f
echo.
echo Done. Eject the card safely, put it in the Raspberry Pi and follow SETUP_GUIDE.md step 7.
pause
