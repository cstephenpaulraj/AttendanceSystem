@echo off
rem TAPO step 1: APP 6 camera alignment. Full-screen alignment pictures on the laptop screen.
rem This app does NOT connect to the camera: aim the Tapo C200 with the Tapo app on your phone.
cd /d "%~dp0"
.venv\Scripts\python app6_camera_alignment.py %*
