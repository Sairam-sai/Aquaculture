@echo off
rem Builds the folder for the Raspberry Pi SD card (aqua_web) from this repository.
rem Usage:  pi_standalone\build_sd_folder.bat F:\aqua_web      (F: = the SD card's "bootfs" drive)
setlocal
set "DEST=%~1"
if "%DEST%"=="" set "DEST=%~dp0..\build\aqua_web"
set "REPO=%~dp0.."
mkdir "%DEST%\models" "%DEST%\models_real" "%DEST%\models_online" "%DEST%\scripts" 2>nul
copy /y "%~dp0pi_app.py" "%DEST%\" >nul
copy /y "%~dp0install_pi.sh" "%DEST%\" >nul
copy /y "%~dp0README_PI.md" "%DEST%\" >nul
copy /y "%~dp0requirements_pi.txt" "%DEST%\" >nul
copy /y "%REPO%\shrimp_health_app.py" "%DEST%\" >nul
copy /y "%REPO%\ui_extras.py" "%DEST%\" >nul
for %%F in (real_shrimp.py gemini_ai.py roboflow_api.py) do copy /y "%REPO%\%%F" "%DEST%\" >nul
copy /y "%REPO%\models_real\*.pt" "%DEST%\models_real\" >nul
copy /y "%REPO%\models_real\known_photos.json" "%DEST%\models_real\" >nul
copy /y "%REPO%\models_online\yoloe-26s-seg.pt" "%DEST%\models_online\" >nul 2>nul
copy /y "%REPO%\models_online\shrimp_text_pe.pt" "%DEST%\models_online\" >nul 2>nul
copy /y "%REPO%\scripts\aerator.py" "%DEST%\scripts\" >nul
copy /y "%REPO%\models\shrimp_disease.pt" "%DEST%\models\" >nul
copy /y "%REPO%\models\count_best.pt" "%DEST%\models\" >nul
copy /y "%REPO%\models\predator_best.pt" "%DEST%\models\" >nul
echo Done: %DEST%
echo Put the SD card in the Pi and run:  bash /boot/firmware/aqua_web/install_pi.sh
endlocal
