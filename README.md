# Touchless Control for Windows

Control the Windows primary display with one hand and a webcam. OpenCV mirrors the camera image, MediaPipe tracks the hand locally, and PyAutoGUI sends mouse and keyboard input in live mode. The app starts paused each time. Camera frames stay in memory.

## Set up and practice

During your first five camera sessions a beginner guide appears beside the image. It tells you what to do next as your hand comes into view, control activates, or you open the menu or keyboard. Practice and calibration have their own hints. Live, preview, practice, and calibration share the same five-session count on this Windows account. A launch that never receives a camera frame does not count. From session six the guide starts hidden. Press **H** with the camera window focused to show or hide it on any session.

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

### Camera keyboard, windows, and YouTube Shorts

In the camera menu, choose **Windows** and pinch a window title to bring it forward, including a minimized window. **More** pages through the list and **Refresh** picks up newly opened windows. Windows can sometimes keep focus in the current app. Choose **Media** to raise or lower system volume one step per pinch, toggle mute, or play/pause the active media session. Playback depends on the player supporting Windows media keys. Both menus work in preview for rehearsal.

Start in preview or live mode and activate with your palm. Hold up **index and little finger together** for 0.8 seconds with middle and ring fingers curled. The menu appears inside the camera window and stays visible above other apps. Move it to one side if needed. Point to highlight a button, then pinch once. While the menu is open, pointing moves the menu cursor and pinching selects a tile. Use **Desktop pointer** or repeat the menu gesture to return to ordinary mouse control.

- **Find app** opens a camera keyboard. Pinch letters to filter the Windows Start menu, then pinch a matching app name to launch it. **More** and **Earlier** page through results. An empty search lists all registered apps. Newly installed apps appear after restarting Touchless.
- **Minimize** minimizes the focused application. To choose a window, use the desktop pointer to click that app first, then reopen the panel by gesture. The camera window itself is excluded.
- **YouTube** opens the home page in your default browser. **Shorts** opens the Shorts feed. Once the feed is focused, pinch **Next Short** to skip or **Prev Short** to go back. The buttons send Down or Up to the foreground window when its title includes YouTube. If a search box is focused, click the video area first using desktop pointer mode.
- **Preview rehearsal** lets you use the full keyboard and menu and see which command a pinch would issue. Start live mode when you want the buttons to affect Windows. Practice and calibration retain their separate workflows.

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

Twenty-two tests passed on Windows with Python 3.12.7. They cover gesture geometry, toggle holds, tracking loss, smoothing, click rearming and cooldown, scroll direction and rate, Back, Escape signaling, desktop command mapping, personal reach profiles, practice scoring, camera keyboard search, panel command routing, and menu holds at simulated frame rates from 8 to 60 FPS. Window and media tests cover paging, refresh, stale windows, restore requests, and media key dispatch. Guide tests cover the five-session limit, simultaneous launches, contextual prompts, and camera image layout. A webcam preview check toggled the sidebar on, off, and on again with isolated session history. A camera smoke test processed eight 640 x 480 frames from the HP True Vision FHD Camera in preview mode. A separate blank-frame check returned no detected hands. A second preview test used 31 real camera frames with synthetic poses to open the menu and select Shorts once, with desktop input disabled.

The camera smoke test suppressed the display and desktop actions. Human gesture accuracy, perceived lag, physical Escape with another window focused, and real clicks or scrolling in applications still need a hands-on check.
