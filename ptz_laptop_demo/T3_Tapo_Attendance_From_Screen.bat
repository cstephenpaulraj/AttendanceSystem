@echo off
rem TAPO step 3: attendance from the laptop screen. APP 5 sends a session that starts now with every student,
rem APP 4 starts it, APP 7 shows the students full-screen, the Tapo C200 looks at the screen and APP 4 marks them.
rem Needs APP 3 running (0_Start_Servers.bat), the students enrolled (S1 to S3) and tapo_camera.txt.
rem Extra options go to APP 4, e.g.  T3_Tapo_Attendance_From_Screen.bat --absent 3 --others 2
cd /d "%~dp0"
if not exist tapo_camera.txt (
  echo tapo_camera.txt not found. Copy tapo_camera_example.txt to tapo_camera.txt and fill in the camera account.
  pause
  exit /b 1
)
.venv\Scripts\python app5_central_system.py now --subject SCRN104 --csv sim\college_students.csv
.venv\Scripts\python app4_attendance.py --subject SCRN104 --source tapo --screen %*
pause
