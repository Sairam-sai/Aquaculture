@echo off
rem Copies the website code and models into hf_space\ so the folder can be uploaded to a Hugging Face Space.
cd /d "%~dp0"
for %%F in (shrimp_health_app.py ui_extras.py real_shrimp.py gemini_ai.py roboflow_api.py) do copy /y "%%F" hf_space\ >nul
if not exist hf_space\scripts mkdir hf_space\scripts
copy /y scripts\aerator.py hf_space\scripts\ >nul
if not exist hf_space\models mkdir hf_space\models
copy /y models\*.pt hf_space\models\ >nul
if not exist hf_space\models_real mkdir hf_space\models_real
copy /y models_real\*.pt hf_space\models_real\ >nul
copy /y models_real\known_photos.json hf_space\models_real\ >nul
if not exist hf_space\models_online mkdir hf_space\models_online
copy /y models_online\yoloe-26s-seg.pt hf_space\models_online\ >nul
copy /y models_online\shrimp_text_pe.pt hf_space\models_online\ >nul
echo Done. Upload everything inside the hf_space folder to your Space (see README "Host it online").
pause
