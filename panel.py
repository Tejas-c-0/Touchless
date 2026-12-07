"""Gesture-operated keyboard and command panel. All geometry is normalized."""
class Panel:
    def __init__(self, apps, list_windows=list):
        self.apps = apps
        self.list_windows = list_windows
        self.section = "menu"
        self.windows = []
        self.window_page = 0
        self.open = False
        self.keyboard = False
        self.query = ""
        self.page = 0
        self.pointer = None

    def rows(self):
        if self.section == "media":
            return [[("Volume -", ("media", "volumedown")), ("Volume +", ("media", "volumeup"))],
                    [("Mute / unmute", ("media", "volumemute")), ("Play / pause", ("media", "playpause"))],
                    [("Menu", "menu")]]
        if self.section == "windows":
            start = self.window_page
            rows = [[(title, ("switch", hwnd))] for title, hwnd in self.windows[start:start+4]]
            return (rows or [[("No windows found", "")]]) + [
                [("Earlier", "win_prev" if start else ""),
                 ("More", "win_next" if start + 4 < len(self.windows) else "")],
                [("Refresh", "windows"), ("Menu", "menu")]]
        if not self.keyboard:
            return [[("Find app", "find"), ("Minimize", "minimize")],
                    [("YouTube", "youtube"), ("Shorts", "shorts")],
                    [("Prev Short", "prev"), ("Next Short", "next")],
                    [("Windows", "windows"), ("Media", "media")],
                    [("Desktop pointer", "close")]]
        matches = [app for app in self.apps if self.query.casefold().strip() in app[0].casefold()]
        results = [(name, ("app", app_id)) for name, app_id in matches[self.page:self.page+2]]
        rows = [[(key, key) for key in row] for row in ("1234567890", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")]
        rows.append([("Space", " "), ("Delete", "del"), ("Menu", "menu")])
        rows.append(results or [("No matches", "")])
        rows.append([("Earlier", "earlier" if self.page else ""),
                     ("More", "more" if self.page + 2 < len(matches) else "")])
        return rows

    def tiles(self):
        rows = self.rows()
        for i, row in enumerate(rows):
            for j, (label, key) in enumerate(row):
                yield (j / len(row), .28 + .70*i/len(rows), (j+1)/len(row),
                       .28 + .70*(i+1)/len(rows)), label, key

    def handle(self, action, active):
        if not active:
            self.pointer = None
            return
        if not action:
            return
        if action[0] == "panel":
            self.open = not self.open
            self.pointer = None
        elif self.open and action[0] == "move":
            self.pointer = tuple(min(.999999, v) for v in action[1:])
        elif self.open and action[0] == "click" and self.pointer:
            x, y = self.pointer
            for (l, t, r, b), _, key in self.tiles():
                if l <= x < r and t <= y < b:
                    return self.select(key)

    def select(self, key):
        if isinstance(key, tuple):
            return key
        if key == "windows":
            self.windows = self.list_windows()
            self.section, self.window_page = "windows", 0
        elif key in ("win_prev", "win_next"):
            self.window_page += 4 if key == "win_next" else -4
        elif key == "media":
            self.section = "media"
        elif key == "find":
            self.keyboard, self.query, self.page = True, "", 0
        elif key == "menu":
            self.keyboard = False
            self.section = "menu"
        elif key == "close":
            self.open, self.pointer = False, None
        elif key in ("more", "earlier"):
            self.page += 2 if key == "more" else -2
        elif key == "del" or len(key) == 1:
            self.query = self.query[:-1] if key == "del" else (self.query + key)[:60]
            self.page = 0
        elif key in ("prev", "next"):
            return ("short", "up" if key == "prev" else "down")
        elif key in ("youtube", "shorts"):
            return ("web", "" if key == "youtube" else "shorts/")
        elif key == "minimize":
            return ("minimize", "")

    def draw(self, cv, frame):
        h, w = frame.shape[:2]
        for (l, t, r, b), label, key in self.tiles():
            over = self.pointer and l <= self.pointer[0] < r and t <= self.pointer[1] < b
            color = (94, 98, 32) if over else (49, 44, 40)
            x, y = int(l*w)+1, int(t*h)+1
            cv.rectangle(frame, (x, y), (int(r*w)-1, int(b*h)-1), color, -1)
            scale = min(.64, max(.3, (b-t)*h/65))
            while label and cv.getTextSize(label, cv.FONT_HERSHEY_SIMPLEX, scale, 1)[0][0] > (r-l)*w-10:
                label = label[:-1]
            cv.putText(frame, label, (x+5, int((t+b)*h/2)+5), cv.FONT_HERSHEY_SIMPLEX,
                       scale, (245, 245, 245) if key else (155, 155, 155), 1, cv.LINE_AA)
        if self.pointer:
            cv.circle(frame, (int(self.pointer[0]*w), int(self.pointer[1]*h)), 6, (50, 240, 255), 2)
