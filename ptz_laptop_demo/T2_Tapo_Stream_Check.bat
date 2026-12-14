@echo off
rem TAPO step 2: check that the laptop receives the Tapo C200 picture (RTSP) and the faces are big enough.
rem Needs tapo_camera.txt (copy tapo_camera_example.txt and fill it in).
cd /d "%~dp0"
if not exist tapo_camera.txt (
  echo tapo_camera.txt not found. Copy tapo_camera_example.txt to tapo_camera.txt and fill in the camera account.
  pause
  exit /b 1
)
.venv\Scripts\python tools\tapo_stream_check.py %*
pause
