# Touchless Control for Windows

Control the Windows primary display with one hand and a webcam. OpenCV mirrors the camera image, MediaPipe tracks the hand locally, and PyAutoGUI sends mouse and keyboard input in live mode. The app starts paused each time. Camera frames stay in memory.

## Set up and practice

Install 64-bit Python 3.12 with the Windows Python launcher. Extract the project, open PowerShell in the folder containing `main.py`, and run these commands. Package installation requires internet access.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --preview
```

Face your palm toward the camera with your wrist below your fingertips. Keep one hand in view. Hold an open palm until the overlay reads **PREVIEW | ACTIVE**. Try pointing and pinching. The yellow ring shows the smoothed pointer in the camera image, and the word **click** confirms a recognized pinch. Preview sends no desktop input.

Press **Esc** to exit. To use the gestures on the desktop, run the following command, then activate with your palm again.

```powershell
.\.venv\Scripts\python.exe main.py
```

## Controls

### Personal reach and target practice

Run `.\.venv\Scripts\python.exe main.py --calibrate` to set how far you need to move your hand. With the camera window focused, point at the top-left of your comfortable reach and press Space. Repeat at the bottom-right. These two points now span the whole primary display. The app stores the four coordinates locally in `%LOCALAPPDATA%\Touchless\reach-camera-0.json` (one file per camera index). Press Esc before the second capture to cancel, rerun to recalibrate, or delete the file to restore defaults.

Run `.\.venv\Scripts\python.exe main.py --practice` to try your reach on five targets. Hold an open palm to activate, point inside each ring, and pinch once. A miss adds to the pinch count and leaves the target in place. Try to finish in five pinches. Press R with the window focused to replay. Both calibration and practice keep desktop input disabled.

### Desktop gestures

- **Toggle control** by holding an open palm, fingers upright, for 0.9 seconds. Change pose before toggling again. Losing hand tracking pauses control immediately. Reacquire the hand and hold the palm to resume.
- **Move the cursor** by extending only your index finger and keeping your thumb apart. By default the center 70% of the camera image maps to the primary screen. Calibration replaces this area with your own reach. Time-based smoothing reduces jitter.
- **Left-click** by aiming, then bringing thumb and index fingertips together for at least 0.06 seconds with the other fingers curled. The click lands at the current pointer. Separate thumb and index in the pointing pose before clicking again. Clicks have a 0.35-second cooldown.
- **Scroll** by extending index, middle, and ring fingers with the little finger curled. Move the whole hand upward to scroll up or downward to scroll down. Each movement of about 5.5% of frame height sends three wheel steps, at most once per 0.16 seconds. Curl your fingers before repositioning for another swipe in the same direction.
- **Go back** by holding index and middle fingers up, with ring and little fingers curled, for 0.8 seconds. This sends Alt+Left once to the focused application. Release before repeating.
- **Emergency stop** by pressing Esc, including when another application has focus. You can also close the preview window or press Ctrl+C in PowerShell. Moving the physical mouse to a primary-screen corner triggers PyAutoGUI's fail-safe on the next desktop action.

## Camera and tracking checks

If the camera fails to open, close other apps using it, open any hardware shutter, and enable camera access for desktop apps in Windows Settings. Try another device with `main.py --preview --camera 1`. If tracking keeps pausing, improve front lighting and keep the wrist and fingertips visible. A gap longer than half a second between processed frames also pauses the controller.

## Verification

Run the automated tests from the project folder.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Eleven tests passed on Windows with Python 3.12.7. They cover gesture geometry, toggle holds, tracking loss, smoothing, click rearming and cooldown, scroll direction and rate, Back, Escape signaling, desktop command mapping, personal reach profiles, and practice scoring. A camera smoke test processed eight 640 x 480 frames from the HP True Vision FHD Camera in preview mode. A separate blank-frame check returned no detected hands.

The camera smoke test suppressed the display and desktop actions. Human gesture accuracy, perceived lag, physical Escape with another window focused, and real clicks or scrolling in applications still need a hands-on check.
