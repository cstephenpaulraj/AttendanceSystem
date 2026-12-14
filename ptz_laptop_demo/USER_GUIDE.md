# PTZ Laptop Demo: User Guide

AI-Driven Classroom Attendance System, PTZ taught-point concept. Five apps that run together on one Windows laptop. Version 2 (26 November 2026): staff-supervised enrolment on a college phone, lecture sessions sent by the college central system, RF reader fallback, lecturer override, encrypted face database backups. Update of 14 December 2026: a Tapo C200 Wi-Fi camera looking at the laptop screen, with a standalone camera alignment app (Section 12.2). Versions and git tags: Section 20.

## 1. What this demo is

One laptop plays every part of the PTZ concept. The laptop webcam stands in for the PTZ camera and for the camera of the dedicated college enrolment phone. The laptop is also the office PC, the Edge AI server and the college central system. The five apps are separate programs. They talk to each other over the laptop's own network address (127.0.0.1), exactly as they would talk over the college network in the real system.

| App | Plays the part of | What it does | Window / address |
|---|---|---|---|
| APP 1 Face capture | Enrolment app on the dedicated college phone | A college staff member logs in, checks the student's ID card, takes 5 photos and sends them to the office PC | Camera window + console |
| APP 2 Enrolment Converter | Office PC | Accepts photos only from a registered college phone with a valid staff login, checks and converts them to database images and face codes, pushes them to the Edge AI, then wipes the photos | http://127.0.0.1:8001 |
| APP 3 Edge AI service | Edge AI server | Face database (only here), sessions and student lists from the central system, attendance, lecturer override, encrypted backups, audit log, pull API | http://127.0.0.1:8002 |
| APP 4 Attendance | Attendance software on the Edge AI | Runs one lecture session: primary camera, standby camera if the primary fails, RF card readers if both fail | Camera window + console |
| APP 5 College central system | The college's central system (simulator) | Sends the student list (with RF card numbers) and the day's lecture sessions; pulls each session's attendance at any time | Console |
| APP 6 Camera alignment | Installer aiming the PTZ camera | Full-screen alignment pictures on the laptop screen; never connects to the camera (Section 12.2) | Full screen |
| APP 7 Screen display | The students in the hall | Started by APP 4 with `--screen`: shows the session's students on the laptop screen for the Tapo camera (Section 12.2) | Full screen |

Rules followed by the demo:

- Enrolment happens only on a registered college phone, under a logged-in college staff member who confirms the student's ID card. Students never use their own phones.
- Student photos stay on the office PC only until the Edge AI confirms it has stored them. Then the office PC deletes them.
- The face database (database images and face codes) is stored ONLY in the Edge AI service. Its encrypted backups are unreadable without the backup key.
- The college central system tells the Edge AI which sessions happen and which students are expected. It gets attendance only, never photos or face codes.

## 2. Can all five apps run on my laptop?

Yes. All apps run at the same time on one laptop, and none of them needs an NVIDIA graphics card. Your "GPU 0" is fine because the face models run on the CPU.

| Item | Needed |
|---|---|
| Windows | Windows 10 or 11, 64-bit |
| Python | 3.10, 3.11, 3.12 or 3.13 (python.org, or your existing Anaconda) |
| Disk space | About 0.5 GB (Python packages about 360 MB, face models 39 MB, code and data less than 50 MB) |
| Memory | 4 GB RAM or more |
| Camera | The built-in laptop webcam (or any USB webcam). Optional: a Tapo C200 Wi-Fi camera on the same Wi-Fi (Section 12.2) |
| Internet | Only during setup, to install the Python packages |

Only one app can use the webcam at a time. Close APP 1 before you start APP 4, and close Teams, Zoom or the Windows Camera app.

## 3. One-time setup

1. Open https://github.com/cstephenpaulraj/AttendanceSystem, click the green **Code** button, then **Download ZIP**.
2. Extract the ZIP. Copy the folder `ptz_laptop_demo` to a short path, for example `C:\Users\<you>\dev\ptz_laptop_demo`. If you have the previous version, replace the whole folder, then run **Reset_Demo_Data.bat** once.
3. If Python is not installed, install Python 3.12 from https://www.python.org/downloads/windows/ and tick **Add python.exe to PATH**. If you prefer your Anaconda, open the **Anaconda Prompt**, go to the folder with `cd C:\Users\<you>\dev\ptz_laptop_demo`, and run `setup_windows.bat` from there.
4. Double-click **setup_windows.bat**. It creates a private Python environment in the `.venv` folder, installs the packages and checks the two face models. It takes about 5 minutes. When it says **Setup complete**, press a key to close it. Run it again after updating from version 1, because version 2 adds the `cryptography` package for encrypted backups.

The face models are already in the `models` folder: YuNet (face detector, MIT licence) and SFace (face recogniser, Apache-2.0 licence). Both are free for commercial use.

## 4. Demo accounts

The real system uses the college login with roles. The demo has fixed accounts, set in `common\config.py`.

| Who | ID | PIN | Used for |
|---|---|---|---|
| College staff | STAFF01 | 1111 | Supervises enrolment on the college phone |
| College staff | STAFF02 | 2222 | Supervises enrolment; second approver |
| College admin | ADMIN01 | 9999 | Second approver for deletions; restores a deleted student |
| Lecturer | L01, L02, L03 | 1001, 1002, 1003 | Overrides attendance of their own sessions |
| Registered enrolment phone | COLLEGE-PHONE-01 | | The device this laptop plays |
| Central system key | college-demo-key | | APP 5 and the pull API |

## 5. Start the two servers (APP 3 and APP 2)

1. Double-click **0_Start_Servers.bat**.
2. Two black windows open: **APP 3 - Edge AI service** and **APP 2 - Enrolment Converter (office PC)**. Leave both open while you use the demo.
3. Your browser opens two dashboards: http://127.0.0.1:8002 (Edge AI) and http://127.0.0.1:8001 (office PC). They refresh by themselves.
4. If Windows Firewall asks, click **Allow**. The apps only use the laptop's own address.

To stop a server, click its black window and press **Ctrl+C**, or close the window.

## 6. APP 5: the college central system sends students and sessions

The Edge AI needs two things from the central system before it can take attendance:

- **The student list**: ID, name, class and RF card number of every student. Enrolment is refused for an ID that is not on this list. The RF card numbers are used by the RF reader fallback.
- **The lecture sessions**: for every session of the day, the session ID, subject, lecturer, hall, start and end time, and the IDs of the students expected. There can be many sessions a day.

Double-click **5_Central_System.bat** for a menu:

| Choice | What it does |
|---|---|
| 1 Send student list | Sends a CSV file with the columns `student_id,name,class_name,rf_card` |
| 2 Send today's sessions | Sends a CSV file with the columns `session_id,subject_code,subject_name,lecturer_id,lecturer_name,hall,start_time,end_time,students` (students separated by spaces; `{date}` in the session ID becomes today's date) |
| 3 List sessions | Shows every session on the Edge AI with its state, mode and counts |
| 4 Pull one session's attendance | Asks for a session ID and prints the attendance |
| 5 Pull all of today's attendance | Prints every session of today and saves `attendance_<date>.csv` |

The simulation (Section 12) makes these CSV files for you. For your own people, copy `sim\college_students.csv` and `sim\timetable.csv` and edit them in Excel or Notepad. Use the hall name `Hall 1`.

## 7. APP 1: supervised face capture with the live webcam

1. Double-click **1_Face_Capture.bat**.
2. The supervising staff member types their **staff ID** (for example STAFF01) and **PIN** (1111). Without a valid staff login the app stops.
3. Type the **Student ID** (for example S001, it must be on the college student list), the **Student name**, then the **Class** (for example MBBS1).
4. The app asks the staff member: *does the student's college ID card match the student in front of you?* Type **Y** only after checking the card. **N** stops the enrolment of that student.
5. The camera window opens. The student sits 50 to 80 cm from the laptop, faces the camera, with light on the face.
6. The message at the top says what to fix: *no face*, *only one person in front of the camera*, *face too small - come closer*, *too dark*, *too bright*, *blurred - hold still*. When the box turns green and it says **READY**, press **SPACE** to take a photo.
7. Take 5 photos. The student turns the head slightly (a little left, right, up) between photos. Or press **A** to switch on auto-capture.
8. After the 5th photo the app sends them to the office PC and prints the answer, for example `Office PC: 5 of 5 photos good -> STORED ON EDGE AI - local photos wiped`.
9. Enter the next student, or leave the Student ID empty and press Enter to quit.

Keys in the camera window: **SPACE** take photo, **A** auto-capture on or off, **ESC** cancel this student.

If APP 2 is not running, the photos are kept in `data\capture_outbox`. Start the servers, then send them with `.venv\Scripts\python app1_face_capture.py --resend --staff STAFF01 --pin 1111`.

**The real enrolment camera.** In the real system APP 1 runs on a dedicated college phone. Recommended: Samsung Galaxy A36 5G or equivalent (50 MP main camera with optical image stabilisation, f/1.8 autofocus, Android Enterprise / Knox kiosk mode, 8 GB RAM), used with its rear camera on a tripod at eye level, 1.0 to 1.2 m from the student, a 10-inch LED ring light and a plain light-grey backdrop. See PTZ_Implementation.md for the full specification.

## 8. APP 2: Enrolment Converter (office PC)

APP 2 works by itself. You only watch its dashboard at http://127.0.0.1:8001. For every student it:

1. refuses the upload unless it comes from a registered college phone (COLLEGE-PHONE-01), with a valid staff ID and PIN, and the staff confirmation that the ID card was checked;
2. checks each photo: exactly one face, face at least 90 pixels wide, not blurred, not too dark or bright, face clearly visible;
3. checks that all photos show the same person;
4. converts each good photo into a standard database image (the face straightened and cut to 112 x 112 pixels) and a face code (128 numbers);
5. needs at least 3 good photos, otherwise it rejects the student and asks for a new capture;
6. pushes the database images to the Edge AI with a shared key, together with the staff ID and phone ID;
7. when the Edge AI confirms, deletes the photos from the office PC. The dashboard shows **photos currently stored on this PC: 0**.

| Status on the dashboard | Meaning |
|---|---|
| STORED ON EDGE AI - local photos wiped | Done |
| REJECTED - only N good photo(s) | Capture this student again; the reason for each photo is listed |
| REJECTED - Edge AI refused: This face is already enrolled as ... | The same face is already enrolled under another ID |
| REJECTED - Edge AI refused: ... already enrolled with a different face | Someone tried to replace a student's face. Two staff must delete the old enrolment first |
| REJECTED - Edge AI refused: ... not in the college student list | The ID was not sent by the central system |
| WAITING FOR EDGE AI | The Edge AI is off; APP 2 retries every 30 seconds and keeps the photos until then |

The job list (`data\office_pc\jobs.json`) keeps names, staff, phone, times and results only, never photos.

## 9. APP 3: Edge AI service

Open http://127.0.0.1:8002. The dashboard shows the lecture sessions (subject, lecturer, time, whether the central system sent them, state, camera mode, counts), every enrolled student with their database images, the supervising staff member and the phone, the time of the last encrypted backup and whether the audit log is intact. The database file is `data\edge_ai\edge_ai.db`.

**Download the attendance as a CSV file (opens in Excel).** At the top of the dashboard, the box **Latest attendance session** shows the session that was started last, with a green **Download CSV** button, and a button for **all sessions of that day** in one file. Every row of the session table also has its own **Download CSV** button. The browser saves the file in your Downloads folder as `attendance_<session ID>.csv` (or `attendance_<date>.csv`). Columns: session_id, subject_code, date, hall, lecturer_id, student_id, name, status, method, in_session_list, time, override_reason. At the end of every session APP 4 also prints the download link. You can download while a session is still running too: students not seen yet show as NOT_YET_SEEN.

APIs for the college central system (key `college-demo-key` in the `X-College-Key` header; open http://127.0.0.1:8002/docs and use **Try it out**):

| Request | Does |
|---|---|
| PUT /api/v1/students | Sends the student list with RF card numbers |
| POST /api/v1/sessions | Sends lecture sessions with their expected students |
| GET /api/v1/sessions?date=2026-11-26 | Lists sessions with counts |
| GET /api/v1/sessions/{session_id}/attendance | One session's attendance, at any time (during or after the session) |
| GET /api/v1/sessions/{session_id}/attendance.csv?key=college-demo-key | The same as a CSV file download |
| GET /api/v1/attendance.csv?date=2026-11-26&key=college-demo-key | Every session of a day as one CSV file download |
| GET /api/v1/attendance?date=2026-11-26 | Every session of a day (also `&subject_code=` and `&hall=`) |

Each record has `student_id`, `name`, `status`, `method`, `in_session_list`, `face_enrolled`, `time` and, if a lecturer changed it, `override` (by, reason, note, original status).

| Status | Meaning |
|---|---|
| PRESENT | Seen by a camera (method FACE) or tapped the RF card while both cameras were down (method RF) |
| ABSENT | On the session list, not seen |
| ON_DUTY | Lecturer override for official duty (paper presentation, sports, other) |
| NOT_IN_LIST | An enrolled student attended, but the central system did not list them for this session |
| NOT_YET_SEEN | The session is still running and the student has not been seen yet |

Each session also shows `origin`: **CENTRAL** (sent by the central system) or **LOCAL** (started at the Edge AI without the central system), and `mode`: CAMERA, STANDBY_CAMERA or RF_FALLBACK.

## 10. APP 4: attendance for a lecture session

1. Close APP 1 if it is open (it holds the webcam). APP 3 must be running and today's sessions must have been sent (Section 6).
2. Double-click **4_Attendance.bat**. It picks the session of Hall 1 that is on now, or the next one today. To choose, add `--session SIM-20261126-ANAT101` or `--subject ANAT101`.
3. The window shows the camera picture and a side panel with the subject, lecturer, session, camera in use and the counts.
4. Box colours: **red** = unknown face; **yellow** = recognised, being confirmed (for example 2/3); **green** = PRESENT; **blue** = NOT IN LIST (enrolled, but not on this session's list). A student is marked after being recognised in 3 frames, so one bad frame cannot mark anyone.
5. Press **Q** to end the session. Every listed student who was not seen is marked ABSENT. The console prints the full list, the time until which the lecturer may override, and the pull API link.

**Camera failure.** If the primary camera cannot be opened or stops giving pictures, APP 4 switches to the standby camera (`--standby`, a webcam number, photos or a video). If both cameras fail, the session switches to **RF reader fallback**: students tap their college RF cards on the reader. A USB RF reader types the card number like a keyboard, so in the demo you type the card number and press Enter (an empty line ends the session), or give a file with `--rf-taps`. Taps are refused while a camera works, and unknown cards are refused.

| Option | Meaning |
|---|---|
| --session ID / --subject CODE | Which session to run (default: the current session of the hall) |
| --local-class MBBS1 | Start a LOCAL session that the central system did not send (flagged LOCAL) |
| --source camera | Primary camera: live webcam (default), a webcam number, `tapo` (Tapo C200, stream1), `tapo2` (stream2), an `rtsp://` address, a photo, a folder, a video, or `fail` |
| --screen | Show the session's students full-screen on the laptop (APP 7) for the Tapo camera; see Section 12.2 for its options |
| --standby fail | Standby camera, same choices (default `fail`, because a laptop has one webcam) |
| --rf-taps file.txt | RF card numbers, one per line, used when both cameras failed |
| --confirm 3 | Frames needed before marking |
| --duration 120 | End the session automatically after 120 seconds |

## 11. Lecturer override (official duty, within 2 days)

A student who was away officially, for example presenting a paper or playing for the college, can be marked **ON_DUTY** by the session's lecturer within 2 days (48 hours) of the end of the session.

1. Open http://127.0.0.1:8002/lecturer (also linked from the dashboard).
2. Choose the session and click **Show** to see its attendance.
3. Type the lecturer ID and PIN (for example L01 and 1001 for the ANAT101 session), the student ID, the new status (ON_DUTY, or PRESENT / ABSENT to correct a mistake), the reason (PAPER_PRESENTATION, SPORTS, OTHER_OFFICIAL_DUTY, CORRECTION) and a note such as the event or letter number. Click **Save override**.

Only the lecturer of that session can override, only for students on the session's list, and only until 48 hours after the session ended. The original status is kept, the change is written to the audit log, and the central system sees the override in the pull API. The same is possible with `POST /api/v1/sessions/{session_id}/override`.

## 12. Simulation through photo synthesis

The simulation builds a complete test classroom and a day of the central system from ordinary portrait photos, so you can run the whole flow without gathering people. The tool `tools\make_simulation.py` synthesises:

- **enrolment shots**: 5 photos per student made from their portraits with small head turns, light changes and zoom;
- **classroom pictures**: 6 pictures of a classroom with 6 people seated in two rows, at different sizes, angles and lighting;
- **a PTZ video**: a wide classroom with everyone seated, and a camera view that moves to each taught point, stops for 1.5 seconds, then moves on;
- **central system files**: `college_students.csv` (students with RF cards RF10001, RF10002 ...), `timetable.csv` (3 sessions today in Hall 1: ANAT101 at 09:00 by L01 with all students, PHYS102 at 11:00 by L02 without the last student, BIOC103 at 14:00 by L03 with all students) and `rf_taps.txt` (cards tapped when both cameras fail, including one unknown card);
- **expected.txt**: who is in every picture.

When a person has 2 or more photos, the last photo is never used for enrolment. It is used only in the classroom pictures, so the test checks recognition on a photo the system has never seen.

Step by step (APP 2 and APP 3 must be running: **0_Start_Servers.bat**):

1. **Collect photos.** Make the folder `sim\people`. Add one folder per person named `<ID>_<Name>`, for example `S001_Asha`, with 2 to 5 clear photos of that person alone. Use photos of people who agree to it, or the ready-made set of 50 synthetic test students (Section 12.1). Optionally add a folder `UNKNOWN_visitor` with a stranger who must not be recognised.
2. **S1_Make_Simulation.bat** creates everything in `sim` and opens the folder.
3. **S2_Central_System_Sends_Students_And_Sessions.bat**: APP 5 sends the student list and today's 3 sessions, then lists them.
4. **S3_Supervised_Enrolment_From_Photos.bat**: APP 1, logged in as STAFF01 on COLLEGE-PHONE-01, sends every student's shots. Watch both dashboards: each student shows "Supervised by STAFF01".
5. **S4_Attendance_Session1_Photos.bat**: session ANAT101 from the classroom pictures with the primary camera. All students PRESENT.
6. **S5_Attendance_Session2_Standby_Camera.bat**: session PHYS102. The primary camera is simulated as failed, the standby camera (the PTZ video) takes over. The student left out of the list is reported **NOT_IN_LIST**.
7. **S6_Attendance_Session3_RF_Fallback.bat**: session BIOC103. Both cameras fail; attendance comes from `sim\rf_taps.txt`. The student whose card is not tapped is ABSENT; the unknown card is refused.
8. **Lecturer override**: open http://127.0.0.1:8002/lecturer, choose BIOC103, and mark the absent student ON_DUTY with L03 / 1003, reason SPORTS.
9. **S7_Check_Recognition.bat**: for each classroom picture, how many faces were found and recognised, wrong matches, and whether strangers stayed unknown.
10. **S8_Central_System_Pulls_Attendance.bat**: APP 5 pulls the attendance of all 3 sessions and saves `attendance_today.csv`.

To start again from an empty database, close APP 2 and APP 3 and run **Reset_Demo_Data.bat**. It deletes the database, its backups and the backup key.

### 12.1 Ready-made test students: 50 synthetic faces

For a bigger test than a handful of volunteers, there is a set of 50 test students in `sim\people` (added 12 December 2026). The set is kept in this folder as `test_students_50.zip` (also in the project files under `ptz_concept/laptop_demo/`). To get `sim\people` back, unzip it into the `sim` folder, so that the student folders end up directly in `sim\people`.

- **No real people.** Every face was made by an AI face generator (StyleGAN2, trained on the public FFHQ face set) and belongs to nobody. No consent is needed. Use them for testing and demonstrations only (the generator was trained on a face set licensed for non-commercial use).
- **50 students:** 25 men (S001 to S025) and 25 women (S026 to S050), Indian faces of about 24 years. The names are made up.
- **Folder names:** `S` + 3-digit number + `_` + name, for example `S001_Arjun_Sharma`, `S026_Priya_Raman`.
- **3 photos per student:** `photo_1.jpg` is the face looking at the camera. `photo_2.jpg` has a small change of head pose and expression. `photo_3.jpg` has different lighting from one side, a different colour of light, a small tilt and zoom, and a slight blur, as another camera would see it. The simulation enrols photos 1 and 2 and keeps photo 3 back for recognition only.

| ID | Name | ID | Name |
|---|---|---|---|
| S001 | Arjun Sharma | S026 | Priya Raman |
| S002 | Rahul Verma | S027 | Ananya Iyer |
| S003 | Karthik Subramanian | S028 | Divya Nair |
| S004 | Vikram Reddy | S029 | Kavya Reddy |
| S005 | Aditya Kulkarni | S030 | Sneha Patil |
| S006 | Rohan Mehta | S031 | Pooja Sharma |
| S007 | Suresh Kumar | S032 | Lakshmi Narayanan |
| S008 | Pranav Nair | S033 | Meera Menon |
| S009 | Siddharth Iyer | S034 | Aishwarya Rao |
| S010 | Manoj Pillai | S035 | Nandini Gupta |
| S011 | Amit Patel | S036 | Shreya Kulkarni |
| S012 | Harish Gowda | S037 | Deepika Pillai |
| S013 | Nikhil Joshi | S038 | Swathi Krishnan |
| S014 | Deepak Yadav | S039 | Neha Verma |
| S015 | Sanjay Rao | S040 | Harini Subramaniam |
| S016 | Abhishek Singh | S041 | Anjali Singh |
| S017 | Vignesh Raman | S042 | Revathi Murugan |
| S018 | Gaurav Chauhan | S043 | Ritu Agarwal |
| S019 | Ajay Menon | S044 | Sowmya Hegde |
| S020 | Rajesh Naidu | S045 | Keerthana Bose |
| S021 | Kunal Desai | S046 | Isha Joshi |
| S022 | Varun Bhat | S047 | Bhavana Shetty |
| S023 | Sandeep Mishra | S048 | Madhuri Desai |
| S024 | Ashwin Krishnan | S049 | Gayathri Venkatesh |
| S025 | Tarun Malhotra | S050 | Tanvi Mehta |

How to use them: run Section 12 from step 2 (**S1_Make_Simulation.bat**). With 50 students the simulation makes 50 enrolment folders, 6 classroom pictures with 6 students each, and a PTZ video with all 50 students seated in two rows (10 taught points).

With 50 students, the 6 classroom pictures show only about 28 different students, because each picture picks 6 students at random. Step 5 (**S4**, session ANAT101 from the pictures) therefore marks about 28 PRESENT and the others ABSENT. That is correct, because those students are not in any picture. To see every student in one session, use the PTZ video, which has all 50 seated: step 6 (**S5**) or `.venv\Scripts\python app4_attendance.py --subject ANAT101 --source sim\classroom.mp4`. More pictures also help: `.venv\Scripts\python tools\make_simulation.py --people sim\people --out sim --scenes 20` shows about 48 of the 50.

How the set was checked (with the demo's own YuNet detector and SFace recogniser):

| Check | Result |
|---|---|
| One face in every photo, passing the enrolment quality checks | 150 of 150 photos |
| Photos of the same student match each other | lowest similarity 0.53, average 0.82 (match threshold 0.40) |
| Different students are not taken for each other at enrolment | closest pair of different students 0.53 on the enrolment shots (duplicate limit 0.55): all 50 accepted |
| Held-back photo 3 recognised against the 50 enrolled students | 50 of 50, every one with a clear lead over the next student |
| Full demo run (APP 5 list, APP 1 supervised enrolment of all 50) | 50 of 50 stored on the Edge AI |
| Classroom pictures (tests\check_scenes.py) | 36 of 36 faces recognised, 0 wrong |
| Session ANAT101 from the 6 classroom pictures | 28 PRESENT (the 28 students who appear in the pictures), 22 ABSENT |
| Session PHYS102 from the PTZ video (standby camera) | 49 PRESENT and S050 NOT_IN_LIST (S050 is left out of that session on purpose) |

Things to know:

- SFace finds faces of one ethnic group more alike than faces of mixed groups. Many faces made at first were too close to each other and would have been refused as duplicates (similarity 0.55 or more). Faces were kept only if SFace saw them as clearly different people. The real system should be checked with real students of the college for the same effect before the face model is chosen (see the face model point in PTZ_Implementation.md).
- The faces are generated. A few have small flaws of AI images (for example odd earrings or hair edges), and photo 3 can show a mirrored strip at a corner from the tilt. They do not affect the test.

### 12.2 Tapo C200 Wi-Fi camera looking at the laptop screen

This test uses a real camera and a real network stream, like the PTZ camera in a hall. The laptop screen plays the classroom: when the attendance session starts, the students' photos appear on the screen, a few at a time, like the PTZ camera stopping at its taught points. The Tapo C200 stands in front of the laptop and looks at the screen. APP 4 reads the camera picture over Wi-Fi (RTSP), recognises the faces and marks attendance.

Three new parts (added 14 December 2026):

| Part | What it does |
|---|---|
| APP 6 Camera alignment (`T1_Camera_Alignment.bat`) | Standalone. Shows full-screen alignment pictures on the laptop. It does NOT connect to the camera, so you aim the camera with the Tapo app on your phone |
| Tapo stream check (`T2_Tapo_Stream_Check.bat`) | Shows the Tapo picture on the laptop with every face found, its size in pixels and, if APP 3 runs, who it is |
| APP 7 Screen display (started by APP 4 with `--screen`) | Shows each taught point full-screen as a classroom: 4 students on the front bench, other students smaller in the rows behind, no names. APP 4 marks them from the camera picture |

**Step 1. Camera account and settings (Tapo app, once).**

1. In the Tapo app, open the camera, tap the gear (Settings), then **Advanced Settings**, then **Camera Account**. Make a user name and a password. This is a local account of the camera, not your TP-Link login. TP-Link explains it in its FAQ "How to View Tapo Camera on PC, NAS, or NVR Using RTSP/ONVIF" (https://www.tp-link.com/us/support/faq/2680/).
2. Find the camera's IP address: Settings, then **Device Info** (or your Wi-Fi router's list of devices). Reserve that address in the router so that it does not change.
3. In the Tapo app, switch **Privacy Mode** off and set **Night Vision** to off or auto. Infrared night vision gives a grey picture with a glare on the screen.
4. The laptop and the camera must be on the same Wi-Fi network.

**Step 2. Tell the demo about the camera (once).**

1. In the `ptz_laptop_demo` folder, copy `tapo_camera_example.txt` to `tapo_camera.txt`.
2. Open `tapo_camera.txt` with Notepad and fill in `TAPO_IP`, `TAPO_USER` and `TAPO_PASSWORD` (the camera account). Keep `TAPO_STREAM=stream1` (1920 x 1080).
3. `tapo_camera.txt` holds the camera password. It is listed in `.gitignore`, so it is never put on GitHub. Do not send it to anyone.

The demo builds the address `rtsp://<user>:<password>@<IP>:554/stream1` from this file. `stream2` (640 x 360) is faster but gives smaller faces.

**Step 3. Aim the camera at the screen (APP 6, no camera connection).**

1. Place the camera 40 to 70 cm in front of the laptop, at the height of the screen's centre, looking straight at it. Tilt the laptop screen so that it is upright.
2. Double-click **T1_Camera_Alignment.bat**. The screen shows the first alignment picture. APP 6 never opens the camera, so the Tapo app can use it freely.
3. On your phone, open the Tapo app and its live view. Use the pan and tilt arrows (and move the camera) until the alignment is good:
   - all four green corner marks (TL, TR, BL, BR) are inside the phone picture, and the screen fills most of it
   - the red centre cross is near the middle of the phone picture
   - the screen looks like a rectangle, not a trapezium (camera straight in front, same height)
   - no window or lamp is reflected on the screen (pictures 3 and 4, plain white and plain black, show reflections best)
4. Keys: **SPACE** or **N** = next picture, **B** = previous, **H** = show or hide the help box (it hides itself after 10 seconds), **Q** or **Esc** = exit.

| Picture | Use |
|---|---|
| 1 Classroom layout | The same classroom picture that APP 7 shows during attendance (4 students on the front bench, smaller students behind). The front-bench faces should be sharp in the phone view |
| 2 Alignment target | Border, corner marks, centre cross, thirds grid and a 5 % safe margin |
| 3 Plain white | Shows dark reflections and how evenly the screen is lit |
| 4 Plain black | Shows bright reflections (windows, lamps) |

Screen tips: brightness about 70 to 80 %; switch off Night light and "content adaptive brightness"; stop the screen from turning off (Windows Settings, System, Power, Screen: Never) for the test. Close the Tapo app's live view when you finish aiming: the C200 serves only a few live streams at once.

**Step 4. Check the stream (optional, recommended).**

Double-click **T2_Tapo_Stream_Check.bat** while APP 6 still shows picture 1 (or start APP 6 again, then the check). The window shows the camera picture with a box round each face and its width in pixels: **green** 80 px or more (good), **yellow** 40 to 79 px (usable), **red** too small. If APP 3 is running, it also shows who each face is and the similarity. Press **Q** to close.

**Step 5. Attendance from the laptop screen.**

1. APP 3 must be running (**0_Start_Servers.bat**) and the students enrolled (simulation steps S1 to S3 with the 50 test students of 12.1).
2. Double-click **T3_Tapo_Attendance_From_Screen.bat**. It does two things:
   - APP 5 (central system) sends a session that starts now, subject SCRN104, with every student of `sim\college_students.csv`.
   - APP 4 starts that session with the Tapo camera (`--source tapo`) and the screen display (`--screen`).
   - At the end, download the result with the green **Download CSV** button on the APP 3 dashboard (http://127.0.0.1:8002), or open the CSV link that APP 4 prints.
3. APP 7 fills the screen. It shows a **home point** (the classroom with the rows behind) for 3 seconds while the camera settles, then one taught point after another (**round 1, scan**). Each taught point is a classroom picture without names:
   - **front bench:** the taught point's 4 students sit side by side, with big faces, like the students a PTZ taught point is aimed at
   - **rows behind:** 7 other students of the same session, drawn smaller (3 in the middle row, 4 in the back row), like the people a real camera also sees behind its taught point

   When APP 4 has marked a front-bench student, a small **green dot** appears on the bench in front of them (blue = NOT IN LIST), with the student's **name above the dot for 2.5 seconds**. The name is written on the bench, below the faces, so it never hides a face from the camera. When all 4 are marked, the next taught point comes after 1 second, otherwise after 6 seconds. **Round 2 (revisit)** puts only the students not yet marked on the front bench. The bottom line shows the taught point and the PRESENT count.

   How the students behind count: they are real students of the same session, so if APP 4 recognises one of them, that student is marked PRESENT. That is correct, because they are in the hall, and a real PTZ camera also sees the rows behind its point. Their faces are small, so they may or may not be recognised; either way every student still gets a turn on the front bench. Students left off with `--absent` never appear, not even behind, and `--others` people appear only on the front bench.
4. After round 2 the screen closes and APP 4 ends the session: listed students who were never recognised become ABSENT. The console prints the full list and the pull API link. **Q** or **Esc** on the screen ends the session early, **P** pauses.
5. Pull the result like any other session: **S8_Central_System_Pulls_Attendance.bat**, or `.venv\Scripts\python app5_central_system.py pull --session <session ID shown in the console>`.

Options (add them after the .bat name, for example `T3_Tapo_Attendance_From_Screen.bat --absent 3 --others 2`):

| Option | Meaning |
|---|---|
| --absent 3 | Leave 3 listed students off the screen; they must come out ABSENT |
| --others 2 | Also show 2 people from `sim\people` who are not on the session list (enrolled ones come out NOT_IN_LIST, `UNKNOWN_*` strangers are never marked) |
| --per-point 6 | Students on the front bench per taught point (default 4, as in the PTZ concept). Fewer = bigger faces |
| --background 0 | Students drawn in the rows behind (default 7; 0 = empty rows) |
| --name-sec 4 | Seconds a marked student's name stays above the green dot (default 2.5; 0 = no names) |
| --point-sec 8 | Seconds per taught point (default 6) |
| --rounds 1 | Scan only, no revisit (default 2) |
| --photo 1 | Which photo of each student to show: `last` (default, photo 3, never used for enrolment), `first`, `1`, `2`, `3` |
| --show-camera | Also show APP 4's camera window (useful with a second monitor) |
| --source tapo2 | Use the camera's small stream2 (640 x 360) |
| --source rtsp://... | Any other RTSP camera |

If the camera cannot be reached, APP 4 says so and does NOT end the session (the students are not marked ABSENT); fix the camera and run T3 again. It does not switch to RF fallback in screen mode. Each T3 run sends a new session (ID `NOW-<date>-<time>-SCRN104`), so you can repeat it as often as you like.

Test in the cloud (14 December 2026, no real Tapo): the laptop screen was played by a virtual 1920 x 1080 screen, and the Tapo by an RTSP server with camera account and password, streaming that screen through a "camera" that shows it smaller, slightly rotated, blurred and with noise (faces about 30 to 60 px wide). Result with the 50 enrolled test students and `--absent 3`: 47 of 47 students on the screen PRESENT, the 3 left off ABSENT, 0 wrong, session finished in 38 seconds. Repeated with the classroom pictures (front bench and rows behind): again 47 of 47 PRESENT, 3 ABSENT, 0 wrong, 43 seconds; more than half of the students were already recognised in a row behind before their turn on the front bench. A wrong camera password was refused with a clear message and the session stayed open. On 14 December 2026 the test was also run with the real C200 on the laptop: 50 of 50 PRESENT.

## 13. Backups, corruption and misuse

**Backups.** APP 3 writes an encrypted copy of its whole database (students, face templates, database images, sessions, attendance, audit log) at every start and within 30 seconds of any change to the face data. Each copy is checked for integrity before it is encrypted, written to every backup folder with a checksum, and the newest 14 are kept. In the demo the backup folder is `data\backup_disk` (it plays the second disk / backup NAS). To keep a second copy on a USB drive, set `BACKUP_DIR2` before starting APP 3, for example `set BACKUP_DIR2=E:\ptz_backup`. The key is `data\keys\backup.key`. In the real system the key is kept offline and split between our office and the college; without it the backups cannot be read, which is why a stolen backup does not expose any face.

**Corruption.** At every start APP 3 checks the database. If it is damaged, APP 3 refuses to start and tells you to restore. Close APP 3, then double-click **Backup_Restore.bat**: it lists every backup and checks each one (checksum, decryption, database check), and when you type YES it restores the newest good one, skipping damaged copies. The damaged database is kept as `edge_ai.db.damaged-<time>`. No student needs to be enrolled again.

**Misuse.** The demo stops these, and writes every attempt to the audit log:

| Risk | Protection |
|---|---|
| A student enrols someone else's face, or enrols on their own phone | Only staff-supervised enrolment on a registered college phone, with the ID card checked |
| An ID that does not exist | Refused unless it is on the central system's student list |
| One person under two IDs | Refused as a duplicate face |
| Staff replace a student's face | Re-enrolment must be the same face; otherwise two staff must delete first |
| Staff delete a student | Needs two different staff (`POST /api/students/{id}/delete` with both IDs and PINs); the face data is kept and can be restored (`/restore`) |
| Anyone changes the audit log directly | Every entry carries the hash of the one before; the dashboard shows **BROKEN** if one was changed (`/api/admin/audit`) |
| Lecturer override abuse | Only the session's lecturer, only within 48 hours, reason required, original status kept, audited |

## 14. Using sample photos instead of the webcam

APP 1 with sample photos (open a Command Prompt in the folder):

| Command | Use |
|---|---|
| `.venv\Scripts\python app1_face_capture.py --photos D:\photos\S001_Asha --class MBBS1 --staff STAFF01 --pin 1111 --id-card-checked` | One student. The folder name gives ID S001 and name Asha |
| `.venv\Scripts\python app1_face_capture.py --batch D:\photos --class MBBS1 --staff STAFF01 --pin 1111 --id-card-checked` | Many students: one sub-folder per student, named `<ID>_<Name>` |

Without `--id-card-checked` the app asks the staff member to confirm each student's ID card.

APP 4 with sample pictures:

| Command | Use |
|---|---|
| `.venv\Scripts\python app4_attendance.py --subject ANAT101 --source D:\photos\group.jpg` | One group photo |
| `.venv\Scripts\python app4_attendance.py --subject ANAT101 --source D:\photos\classroom` | A folder of pictures, shown one by one |
| `.venv\Scripts\python app4_attendance.py --subject ANAT101 --source D:\videos\class.mp4` | A video (mp4, avi, mov, mkv, wmv) |

## 15. Test results

The apps were tested end to end on a Linux test machine with the same packages (OpenCV 4.14, FAISS 1.16, CPU only). The test faces were publicly available sample photos: 6 enrolled people and 1 stranger, with 2 to 6 photos per person.

| Test | Result |
|---|---|
| Central system sends 6 students and 3 sessions | Stored; sessions listed with 6, 5 and 6 expected students |
| Enrolment with a wrong staff PIN | Stopped before any photo is sent |
| Supervised enrolment of 6 students | 6 of 6 stored, each recorded as supervised by STAFF01 on COLLEGE-PHONE-01; office photos wiped |
| Upload from an unregistered phone | Refused |
| ID not on the college student list | Refused |
| Same face under a second ID | Refused as a duplicate |
| Re-enrolment of a student with a different face | Refused |
| Delete approved by the same staff member twice | Refused; delete with STAFF01 + ADMIN01 worked, restore worked |
| Session 1, primary camera, classroom pictures | 6 of 6 PRESENT, stranger not marked |
| Session 2, primary camera failed, standby camera video | Switched to the standby camera; 5 PRESENT, the unlisted student NOT_IN_LIST |
| Session 3, both cameras failed, RF taps | Switched to RF fallback; 5 PRESENT (RF), 1 ABSENT, unknown card refused |
| Both webcams missing, RF cards typed on the keyboard | RF fallback started automatically and marked the typed cards |
| Lecturer override | Wrong lecturer refused; right lecturer changed ABSENT to ON_DUTY (SPORTS), original kept; override after 48 hours refused |
| Pull API | Refused without the key; JSON and CSV with status, method, list flag and override |
| LOCAL session (not from the central system) | Flagged LOCAL in the pull API |
| Database deliberately damaged | APP 3 refused to start; restore skipped a damaged backup copy and restored the newest good one from the second folder; all 6 students and sessions back |
| Audit log entry changed directly in the database | Detected: chain reported broken at that entry |
| Recognition in single classroom pictures (one frame each) | 29 of 31 student faces recognised, 0 wrong matches, 5 of 5 strangers left unknown |
| Laptop screen + RTSP camera stream (14 December 2026, 50 test students, `--absent 3`) | 47 of 47 shown students PRESENT, 3 ABSENT, 0 wrong, 38 seconds; with the classroom pictures 47 of 47, 3 ABSENT, 0 wrong, 43 seconds (Section 12.2) |
| Wrong camera password | Refused by the camera (401); session left open, nobody marked ABSENT |

The two single-frame misses were students recognised in other pictures and in the video, so they were still marked PRESENT. Not tested here: a real laptop webcam and real Windows. Please run Sections 7 and 10 on your laptop.

## 16. Settings

Settings are in `common\config.py`. You can also set them for one run in a Command Prompt, for example `set MATCH_THRESHOLD=0.45` before starting an app.

| Setting | Default | Meaning |
|---|---|---|
| MATCH_THRESHOLD | 0.40 | Similarity needed to recognise a face (higher = stricter) |
| CONFIRM_FRAMES | 3 | Frames before a student is marked |
| PHOTOS_PER_STUDENT / MIN_GOOD_PHOTOS | 5 / 3 | Photos APP 1 takes / good photos APP 2 needs |
| DUPLICATE_THRESHOLD | 0.55 | Similarity at which a new enrolment is refused as a duplicate |
| SAME_PERSON_MIN | 0.45 | Photos of one student, and a re-enrolment, must agree at least this much |
| HALL | Hall 1 | The hall this Edge AI plays |
| STAFF_ACCOUNTS / LECTURER_ACCOUNTS | see Section 4 | Demo accounts as `ID:PIN,ID:PIN` |
| ENROLMENT_DEVICES / ENROLMENT_DEVICE_ID | COLLEGE-PHONE-01 | Registered enrolment phones / the phone this laptop plays |
| OVERRIDE_WINDOW_HOURS | 48 | How long after a session the lecturer may override |
| BACKUP_DIR / BACKUP_DIR2 | data\backup_disk / empty | Backup folders (second one optional, for example a USB drive) |
| BACKUP_KEEP | 14 | Encrypted copies kept in each folder |
| COLLEGE_API_KEY / EDGE_PUSH_KEY | college-demo-key / ptz-demo-key | Keys of the central system and of the office PC |
| EDGE_PORT / OFFICE_PORT | 8002 / 8001 | Ports of APP 3 / APP 2 |
| TAPO_IP, TAPO_USER, TAPO_PASSWORD, TAPO_STREAM, TAPO_PORT | from `tapo_camera.txt` / stream1 / 554 | Tapo C200 camera account and stream |
| SCREEN_PER_POINT / SCREEN_POINT_SEC / SCREEN_ROUNDS / SCREEN_BACKGROUND / SCREEN_NAME_SEC | 4 / 6 / 2 / 7 / 2.5 | Screen display: front-bench students per taught point, seconds per point, rounds, students in the rows behind, seconds a marked name shows |

## 17. Troubleshooting

| Problem | Fix |
|---|---|
| "Python 3.10 or newer was not found" | Install Python 3.12 with "Add python.exe to PATH", or run setup_windows.bat from the Anaconda Prompt |
| "No module named cryptography" | Run setup_windows.bat again (version 2 adds this package) |
| "Wrong staff ID or PIN" | Use STAFF01 / 1111 (Section 4) |
| "not in the college student list" | Send the student list first (5_Central_System.bat, choice 1) |
| "No session sent by the central system for Hall 1 today" | Send today's sessions (choice 2), or use `--local-class MBBS1` |
| "Could not open camera 0" | Close APP 1 / APP 4, Teams, Zoom, Camera app. Try `--camera 1` (APP 1) or `--source 1` (APP 4). Without a camera, APP 4 goes to RF fallback |
| "The Edge AI database ... is damaged" | Close APP 3 and run Backup_Restore.bat |
| A student is never recognised | Enrol again with more light and 5 good photos; sit closer; lower MATCH_THRESHOLD to 0.36 |
| Two students mixed up | Raise MATCH_THRESHOLD to 0.45 and enrol again with better photos |
| Port already in use | Another copy is running; close it, or set EDGE_PORT / OFFICE_PORT |
| "Tapo camera not set up" | Copy tapo_camera_example.txt to tapo_camera.txt and fill it in (Section 12.2, step 2) |
| "cannot open rtsp://***@..." | Check the IP address, the camera account (not the TP-Link login), that laptop and camera are on the same Wi-Fi, and that Privacy Mode is off. Close the Tapo app's live view and VLC |
| Tapo picture late or jerky | Move the camera nearer the Wi-Fi router, or use `--source tapo2`. APP 4 always uses the newest picture, so a delay does not mark anyone wrongly |
| Faces on the screen not recognised | Run T2: faces should be green (80 px or more). Bring the camera closer, use `--per-point 2`, remove reflections, set screen brightness 70 to 80 % |
| The screen display does not cover the whole screen | Set Windows display scaling to 100 %, or press Win + Up on the APP 7 window |

## 18. What this demo does not do (compared with the real PTZ system)

- It does not move a real PTZ camera or store taught points. The simulation video imitates the camera visiting taught points; the standby camera is a second source on the same laptop. In the Tapo test (12.2) the camera stays still and the screen changes the students instead; the C200's own pan and tilt are used only for aiming, by hand in the Tapo app.
- It reads RF cards typed on the keyboard or from a file, not from the hall's real RF readers, whose interface the college still has to confirm.
- It has no liveness (anti-photo) check at enrolment and no Android kiosk app; APP 1 on the laptop plays the college phone.
- Accounts and PINs are fixed demo values; the real system uses the college login with roles and OTP.
- The backup key sits next to the data; in the real system it is kept offline and split. There is no RAID mirror or backup NAS on a laptop.
- The central system API format is our proposal until the college shares its own specification.

## 19. Files in this folder

| File | What it is |
|---|---|
| setup_windows.bat | One-time setup |
| 0_Start_Servers.bat | Starts APP 3 and APP 2 and opens their dashboards |
| 1_Face_Capture.bat, 4_Attendance.bat, 5_Central_System.bat | Start APP 1, APP 4, APP 5 |
| S1_ ... S8_ .bat | Simulation steps 1 to 8 (Section 12) |
| Backup_Restore.bat | Lists, checks and restores the encrypted face database backups |
| Reset_Demo_Data.bat | Deletes all demo data |
| app1_face_capture.py ... app5_central_system.py | The five apps |
| app6_camera_alignment.py, T1_Camera_Alignment.bat | APP 6 camera alignment (no camera connection) |
| app7_screen_display.py | APP 7 students on the laptop screen (started by APP 4 `--screen`) |
| T2_Tapo_Stream_Check.bat, tools\tapo_stream_check.py | Checks the Tapo stream and face sizes |
| T3_Tapo_Attendance_From_Screen.bat | Attendance from the laptop screen with the Tapo camera |
| tapo_camera_example.txt | Template for `tapo_camera.txt` (camera account; never committed) |
| common\ | Shared settings, face engine (YuNet + SFace) and picture sources |
| tools\make_simulation.py | Photo synthesis and central system files for the simulation |
| test_students_50.zip | 50 synthetic test students, 3 photos each; unzip into `sim` to get `sim\people` (Section 12.1) |
| tools\restore_backup.py | Backup check and restore |
| tools\download_models.py | Checks and, if needed, downloads the face models |
| tests\check_scenes.py | Recognition check against sim\expected.txt |
| models\ | The two face models (YuNet MIT, SFace Apache-2.0) |
| data\ | Created when the apps run: Edge AI database, backups, backup key, office job log, unsent photos |

## 20. Versions and git tags

The GitHub repository is https://github.com/cstephenpaulraj/AttendanceSystem (branch `main`). These commits are the reference points of the laptop demo:

| Commit | Tag (to create) | What it is |
|---|---|---|
| 9f8453b | 50_Person_Simulation | Baseline of the 50-person simulation: the demo with `test_students_50.zip` (50 synthetic students, 3 photos each), tested 50 of 50 enrolled, classroom pictures 36 of 36, PTZ video all 50 |
| f210602 (14 December 2026) | none yet (optional, for example Tapo_Screen_Test) | Tapo C200 screen test: APP 6 camera alignment, APP 7 screen display, `--source tapo` and `--screen` in APP 4 (Section 12.2) |

GitHub does not let Claude create tags in this repository, so the tag `50_Person_Simulation` is created by you, once. Either way works.

**With Git for Windows** (https://git-scm.com/download/win). Your `C:\Users\cstep\dev\ptz_laptop_demo` folder is a plain copy without git, so clone the repository into a separate folder:

```
cd C:\Users\cstep\dev
git clone https://github.com/cstephenpaulraj/AttendanceSystem.git AttendanceSystem_git
cd AttendanceSystem_git
git tag -a 50_Person_Simulation 9f8453b -m "50-person simulation baseline (test_students_50.zip)"
git push origin 50_Person_Simulation
```

Git asks you to sign in to GitHub the first time. Check with `git show 50_Person_Simulation --stat`.

**On the GitHub website.** Open the repository, then **Releases**, then **Draft a new release**. Under **Choose a tag** type `50_Person_Simulation` and pick **Create new tag on publish**. Set **Target** to commit `9f8453b` (Recent commits list). Title: "50-person simulation baseline". Click **Publish release**.

To get the baseline later: `git checkout 50_Person_Simulation`, or on GitHub open **Tags**, then `50_Person_Simulation`, then **Download ZIP**.

