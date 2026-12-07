"""Windows webcam gesture controller."""
import argparse
import ctypes
import os
import sys
from pathlib import Path
import threading
import time
import subprocess

from gestures import Controller, interpret
from practice import Practice, Reach, load_reach, save_reach, target_radius
from desktop import execute, installed_apps, open_windows, pin_panel
from panel import Panel
from guide import claim_session, draw_guide, instructions


def watch_escape(stop):
    while not stop.is_set():
        if ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
            stop.set()
        stop.wait(0.01)


def dispatch(mouse, action, size):
    kind, *args = action
    if kind == "move":
        # Leave the fail-safe corners accessible to the physical mouse.
        x, y = (1 + round(v * (n - 3)) for v, n in zip(args, size))
        mouse.moveTo(x, y)
    elif kind == "click":
        mouse.click()
    elif kind == "scroll":
        mouse.scroll(args[0])
    elif kind == "back":
        mouse.hotkey("alt", "left")


def run(args):
    import cv2
    import mediapipe as mp
    import pyautogui as mouse

    mouse.FAILSAFE = True
    mouse.PAUSE = 0.01
    size = mouse.size()
    window = "Touchless | Esc to stop"
    panel = None
    if not (args.practice or args.calibrate):
        try:
            apps = installed_apps()
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"Windows app list unavailable: {error}")
            apps = []
        panel = Panel(apps, lambda: open_windows(window))
    stop = threading.Event()
    threading.Thread(target=watch_escape, args=(stop,), daemon=True).start()
    camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    profile = Path(os.environ["LOCALAPPDATA"]) / "Touchless" / f"reach-camera-{args.camera}.json"
    reach = load_reach(profile)
    control = Controller(reach)
    first_corner = None
    exercise = Practice() if args.practice else None
    live = not (args.preview or args.practice or args.calibrate)
    last_event, show_until = "", 0
    guide_started = guide_visible = False
    guide_session = None
    try:
        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(args.camera)
        if not camera.isOpened():
            raise RuntimeError("Cannot open camera. Check Windows camera access or try --camera 1.")
        with mp.solutions.hands.Hands(max_num_hands=1, model_complexity=0,
                                      min_detection_confidence=0.65,
                                      min_tracking_confidence=0.65) as tracker:
            cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
            while not stop.is_set():
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Camera stopped delivering frames. Check the camera and restart.")
                frame = cv2.flip(frame, 1)
                hands = tracker.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).multi_hand_landmarks
                h, w = frame.shape[:2]
                sample = None
                if hands:
                    sample = interpret(hands[0].landmark, w, h)
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame, hands[0], mp.solutions.hands.HAND_CONNECTIONS)
                now = time.monotonic()
                action = None if args.calibrate else control.update(sample, now)
                if stop.is_set():
                    break
                was_open = bool(panel and panel.open)
                command = panel.handle(action, control.active) if panel else None
                if panel and panel.open != was_open:
                    pin_panel(window, panel.open)
                if command:
                    try:
                        if live:
                            last_event = execute(command, mouse, window)
                        elif command[0] == "switch":
                            last_event = "Preview: switch window"
                        else:
                            last_event = f"Preview: {command[0]} {command[1]}"
                    except OSError as error:
                        last_event = f"Action failed: {error}"
                    show_until = now + 2
                if action and not was_open and action[0] != "panel":
                    if live:
                        dispatch(mouse, action, size)
                    if action[0] == "move":
                        cv2.circle(frame, reach.image_point(*action[1:], w, h), 8, (0, 255, 255), 2)
                    else:
                        last_event, show_until = " ".join(map(str, action)), now + 0.75
                status = "ACTIVE" if control.active else "PAUSED"
                mode = "LIVE" if live else "PREVIEW"
                pose = sample.pose if sample else "no hand"
                lines = [f"{mode} | {status} | {pose}", "Hold open palm to toggle | Esc exits"]
                if panel:
                    if panel.open:
                        panel.draw(cv2, frame)
                        lines[1] = ("Find app: " + panel.query if panel.keyboard
                                    else "Point at a button, then pinch")
                    else:
                        lines.append("Menu: hold index + pinky up")
                if exercise:
                    exercise.update(action, control.active, reach, w, h)
                    if exercise.target:
                        cv2.circle(frame, reach.image_point(*exercise.target, w, h),
                                   target_radius(reach, w, h), (0, 200, 255), 3)
                        lines.append("Aim inside the ring and pinch")
                    else:
                        lines.append("Practice complete! Press R to play again")
                    lines.append(f"Targets: {exercise.hits}/5   Pinches: {exercise.attempts}")
                if args.calibrate:
                    corner = "bottom-right" if first_corner else "top-left"
                    lines = ["Reach calibration | Esc cancels",
                             f"Point at a comfortable {corner} corner; press Space"]
                if now < show_until:
                    lines.append(last_event)
                for row, line in enumerate(lines):
                    origin = (10, 24 + row * 25)
                    for color, thickness in [((0, 0, 0), 4), ((255, 255, 255), 1)]:
                        cv2.putText(frame, line, origin, cv2.FONT_HERSHEY_SIMPLEX,
                                    0.56, color, thickness, cv2.LINE_AA)
                if not guide_started:
                    guide_session = claim_session(profile.parent / "beginner-guide")
                    guide_visible = guide_session is not None
                    guide_started = True
                if guide_visible:
                    tips = instructions(sample is not None, control.active, panel, exercise,
                                        args.calibrate, first_corner)
                    frame = draw_guide(cv2, frame, guide_session, tips, live)
                else:
                    for color, thickness in [((0, 0, 0), 3), ((255, 255, 255), 1)]:
                        cv2.putText(frame, "H: beginner guide", (10, h-12), cv2.FONT_HERSHEY_SIMPLEX,
                                    .5, color, thickness, cv2.LINE_AA)
                cv2.imshow(window, frame)
                key = cv2.waitKey(1) & 0xff
                if key == 27 or stop.is_set() or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key in (ord("h"), ord("H")):
                    guide_visible = not guide_visible
                if exercise and key in (ord("r"), ord("R")):
                    exercise = Practice()
                if args.calibrate and key == 32 and sample and sample.pose == "point":
                    if first_corner is None:
                        first_corner = (sample.x, sample.y)
                    else:
                        try:
                            calibrated = Reach(*first_corner, sample.x, sample.y)
                        except ValueError:
                            first_corner = None
                            last_event, show_until = "Corners too close or reversed; retry", now + 2
                            continue
                        save_reach(profile, calibrated)
                        print(f"Saved reach area to {profile}")
                        break
    except mouse.FailSafeException:
        print("Stopped by the mouse corner fail-safe.")
    finally:
        stop.set()
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--preview", action="store_true", help="Display gestures without sending desktop input")
    modes.add_argument("--practice", action="store_true", help="Aim and pinch five targets without desktop input")
    modes.add_argument("--calibrate", action="store_true", help="Save your comfortable reach area for this camera")
    parser.add_argument("--camera", type=int, default=0, help="Windows camera index (default 0)")
    options = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(1, "This prototype requires Windows.\n")
    try:
        run(options)
    except (RuntimeError, ImportError, OSError) as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        pass
