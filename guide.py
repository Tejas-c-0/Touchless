"""First-run help displayed alongside the camera image."""
GUIDED_SESSIONS = 5


def claim_session(directory):
    """Each successful exclusive create reserves one guided camera launch."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        for number in range(1, GUIDED_SESSIONS + 1):
            try:
                (directory / f"session-{number}").touch(exist_ok=False)
            except FileExistsError:
                continue
            return number
    except OSError:
        print("Guide history could not be saved. Showing help for this session.")
        return 0
    return None


def instructions(tracked, active, panel, exercise, calibrating, first_corner):
    if calibrating:
        corner = "bottom right" if first_corner else "top left"
        return ("Set your reach", f"Point to the {corner} of the area you can reach comfortably. "
                "Press Space with the camera window focused.",
                "After both corners are saved, restart in preview to try your reach.")
    if not tracked:
        return ("Show one hand", "Face your palm toward the camera. Keep your wrist and all "
                "fingertips in the picture.", "Once your hand is visible, hold your palm open to activate.")
    if not active:
        return ("Activate control", "Raise all four fingers and hold still for about one second. "
                "Look for ACTIVE above the camera image.", "Lower your fingers, then point with just your index finger.")
    if exercise:
        if exercise.target is None:
            return ("Practice complete", "Check the pinch count. Five pinches means you hit each "
                    "target on the first try.", "Press R with the camera focused to play again.")
        return ("Hit the ring", "Point with your index finger. When the pointer is inside the target, "
                "touch your thumb and index fingertips together.", "Separate them before aiming for the next ring.")
    if panel and panel.open and panel.section == "windows":
        return ("Switch windows", "Pinch the title of the window you want to bring forward. "
                "A minimized window will reopen.", "Choose More for another page or Refresh to update the list.")
    if panel and panel.open and panel.section == "media":
        return ("Control sound", "Point at Volume + or Volume - and pinch once per step. "
                "Mute silences the sound. Pinch it again to unmute.", "Play / pause controls the active media player.")
    if panel and panel.open and panel.keyboard:
        return ("Find an app", "Point at a letter until it lights up. Pinch once, then separate your "
                "fingers. Repeat to spell part of an app name.", "Pinch a matching app name to launch it. Choose Menu to go back.")
    if panel and panel.open:
        return ("Pick a button", "Point until a button lights up, then pinch thumb and index together. "
                "Separate them after each selection.", "Try Find app for the keyboard, or Shorts followed by Next Short to skip.")
    return ("Point and click", "Raise only your index finger to move the pointer. Aim, then touch "
            "thumb and index together to click.", "For the menu, raise index and little finger together for one second. Curl the other two.")


def draw_guide(cv, frame, session, tips, live):
    import numpy as np

    height, width = frame.shape[:2]
    side = 340
    out = np.zeros((max(height, 390), width + side, 3), dtype=frame.dtype)
    out[:height, :width] = frame
    out[:, width:] = (43, 35, 29)
    left = width + 16
    font = cv.FONT_HERSHEY_SIMPLEX

    def write(line, y, scale=.55, color=(240, 239, 236)):
        cv.putText(out, line, (left, y), font, scale, color, 1, cv.LINE_AA)

    def paragraph(text, y):
        line = ""
        for word in text.split():
            candidate = (line + " " + word).strip()
            if cv.getTextSize(candidate, font, .55, 1)[0][0] > side - 32:
                write(line, y)
                y += 23
                line = word
            else:
                line = candidate
        write(line, y)
        return y + 23

    accent = (130, 223, 167)
    write(f"Beginner guide   {session} of 5" if session else "Beginner guide", 31, .62, accent)
    write("Live desktop control" if live else "Practice without desktop input", 59, .5)
    cv.line(out, (left, 74), (width + side - 16, 74), (90, 79, 71), 1)
    title, body, followup = tips
    write(title, 109, .76)
    end = paragraph(body, 141)
    write("Next", end + 15, .52, accent)
    paragraph(followup, end + 41)
    write("H  Hide guide      Esc  Stop", out.shape[0] - 19, .52, accent)
    return out
