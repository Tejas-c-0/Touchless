"""Windows Start menu catalog and camera-panel commands."""
import ctypes
from ctypes import wintypes
import json
import subprocess
import webbrowser


def installed_apps():
    script = ("[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); "
              "ConvertTo-Json -Compress -InputObject @(Get-StartApps | Select-Object Name,AppID)")
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, encoding="utf-8", timeout=15, check=True,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    return sorted((app["Name"], app["AppID"]) for app in json.loads(result.stdout)
                  if app.get("Name") and app.get("AppID"))


def foreground():
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user.GetForegroundWindow()
    title = ctypes.create_unicode_buffer(1024)
    user.GetWindowTextW(wintypes.HWND(hwnd), title, len(title))
    return hwnd, title.value


def open_windows(camera_title):
    """Snapshot ordinary visible top-level windows, including minimized ones."""
    user = ctypes.windll.user32
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, unused):
        hwnd = wintypes.HWND(handle)
        if not user.IsWindowVisible(hwnd) or user.GetWindowLongW(hwnd, -20) & 0x80:
            return True
        title = ctypes.create_unicode_buffer(1024)
        user.GetWindowTextW(hwnd, title, len(title))
        if title.value and title.value not in (camera_title, "Program Manager"):
            windows.append((title.value, handle))
        return True

    user.EnumWindows(visit, 0)
    return windows


def pin_panel(title, enabled):
    """Keep the camera visible while leaving the selected app in focus."""
    user = ctypes.windll.user32
    user.FindWindowW.restype = wintypes.HWND
    hwnd = user.FindWindowW(None, title)
    if hwnd:
        # HWND_TOPMOST / HWND_NOTOPMOST, with NOMOVE | NOSIZE | NOACTIVATE.
        user.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-1 if enabled else -2),
                          0, 0, 0, 0, 0x13)


def execute(command, mouse, window):
    kind, value = command
    if kind == "media":
        mouse.press(value)
        return "Media key sent"
    if kind == "switch":
        user = ctypes.windll.user32
        hwnd = wintypes.HWND(value)
        if not user.IsWindow(hwnd) or not user.IsWindowVisible(hwnd):
            return "Window closed. Choose Refresh."
        if user.IsIconic(hwnd):
            user.ShowWindow(hwnd, 9)  # SW_RESTORE
        return "Window selected" if user.SetForegroundWindow(hwnd) else "Windows kept the current focus"
    if kind == "app":
        subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + value])
        return "Launch requested"
    if kind == "web":
        ok = webbrowser.open("https://www.youtube.com/" + value, new=2)
        return "Opened in browser" if ok else "Could not open browser"
    hwnd, title = foreground()
    if not hwnd or not title or title == window:
        return "Focus the app you want to control first"
    if kind == "minimize":
        ctypes.windll.user32.ShowWindowAsync(wintypes.HWND(hwnd), 6)
        return "Minimize requested"
    if kind == "short":
        if "youtube" not in title.casefold():
            return "Focus a YouTube Shorts tab first"
        mouse.press(value)
        return "Next Short" if value == "down" else "Previous Short"
    raise ValueError("Unknown panel command")
