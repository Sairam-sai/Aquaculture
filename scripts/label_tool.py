"""Simple labelling tool for real-shrimp tray photos (opens in its own window).

Start it by double-clicking  "Label photos.bat"  in C:\\Aquaculture.

Each photo opens with boxes already drawn by the website's models (blend of all shrimp finders +
health model). Fix them:
  - Pick a class on the right (or press 1-7), then DRAG on the photo to draw a new box.
  - CLICK a box to select it (thick outline). Then click a class to change it, press Delete to
    remove it, or drag it to move it. Drag a corner of the selected box to resize it.
  - Next / Prev (or the arrow keys) go to the other photos. Your work is saved automatically.
Saved in "<photo folder>\\labels\\":  <photo>.txt (YOLO format), <photo>.json, classes.txt

    .venv\\Scripts\\python.exe scripts\\label_tool.py ["photo folder"]
"""
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FOLDER = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Images for testing"
LABELS = FOLDER / "labels"
CLASSES = ["healthy", "white_spot", "red_head", "black_gill", "yellow_head", "white_spot+black_gill", "feed"]
COLORS = ["#16a34a", "#f8fafc", "#ef4444", "#111827", "#eab308", "#a855f7", "#f97316"]
TEXT = ["white", "black", "white", "white", "black", "white", "black"]
FROM_MODEL = {"Healthy": 0, "WSSV": 1, "BG": 3, "YellowHead": 4, "BG_WSSV": 5}
EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


class Tool:
    def __init__(self, root):
        self.root = root
        self.files = sorted(p for p in FOLDER.iterdir() if p.suffix.lower() in EXT)
        if not self.files:
            messagebox.showerror("Label photos", f"No photos found in\n{FOLDER}")
            root.destroy()
            return
        LABELS.mkdir(exist_ok=True)
        (LABELS / "classes.txt").write_text("\n".join(CLASSES) + "\n", encoding="utf-8")
        self.i, self.cls, self.sel, self.drag = 0, 0, None, None
        self.boxes = []  # [x1, y1, x2, y2, class] in photo pixels
        self.models = None

        root.title("Label photos")
        root.configure(bg="#0f172a")
        sh = root.winfo_screenheight()
        self.view_h = max(400, sh - 170)
        left = tk.Frame(root, bg="#0f172a")
        left.pack(side="left", fill="both", expand=True)
        self.title = tk.Label(left, font=("Segoe UI", 13, "bold"), fg="white", bg="#0f172a")
        self.title.pack(anchor="w", padx=8, pady=(6, 2))
        self.canvas = tk.Canvas(left, bg="#1e293b", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True, padx=8)
        self.status = tk.Label(left, font=("Segoe UI", 10), fg="#cbd5e1", bg="#0f172a", anchor="w", justify="left")
        self.status.pack(fill="x", padx=8, pady=4)

        side = tk.Frame(root, bg="#0f172a", width=240)
        side.pack(side="right", fill="y", padx=8, pady=8)
        tk.Label(side, text="Class (press 1-7)", font=("Segoe UI", 12, "bold"), fg="white",
                 bg="#0f172a").pack(anchor="w", pady=(0, 4))
        self.cbtn = []
        for k, name in enumerate(CLASSES):
            b = tk.Button(side, text=f"{k + 1}  {name.replace('_', ' ')}", font=("Segoe UI", 11, "bold"),
                          bg=COLORS[k], fg=TEXT[k], activebackground=COLORS[k], relief="raised", bd=3,
                          anchor="w", command=lambda k=k: self.set_class(k))
            b.pack(fill="x", pady=2)
            self.cbtn.append(b)
        tk.Label(side, bg="#0f172a").pack(pady=4)
        big = dict(font=("Segoe UI", 12, "bold"), bd=3)
        tk.Button(side, text="🗑  Delete box  (Del)", bg="#7f1d1d", fg="white", command=self.delete, **big).pack(fill="x", pady=2)
        tk.Button(side, text="↺  Redo with models", bg="#334155", fg="white", command=self.predict_again, **big).pack(fill="x", pady=2)
        tk.Label(side, bg="#0f172a").pack(pady=4)
        tk.Button(side, text="💾  Save  (S)", bg="#0d9488", fg="white", command=self.save, **big).pack(fill="x", pady=2)
        nav = tk.Frame(side, bg="#0f172a")
        nav.pack(fill="x", pady=2)
        tk.Button(nav, text="◀ Prev", bg="#334155", fg="white", command=lambda: self.go(-1), **big).pack(side="left", expand=True, fill="x")
        tk.Button(nav, text="Next ▶", bg="#2563eb", fg="white", command=lambda: self.go(1), **big).pack(side="left", expand=True, fill="x")
        self.count = tk.Label(side, font=("Segoe UI", 11), fg="#e2e8f0", bg="#0f172a", justify="left", anchor="w")
        self.count.pack(fill="x", pady=8)
        tk.Label(side, text=("How to:\n• Drag on the photo = new box\n• Click a box = select it\n"
                             "• Drag it = move, drag a corner = resize\n• Class button = change class\n"
                             "• Del = delete the selected box\n• ← → = previous / next photo\n"
                             "Saved automatically."), font=("Segoe UI", 10), fg="#94a3b8", bg="#0f172a",
                 justify="left").pack(anchor="w", side="bottom")

        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.motion)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        root.bind("<Delete>", lambda e: self.delete())
        root.bind("<BackSpace>", lambda e: self.delete())
        root.bind("<Left>", lambda e: self.go(-1))
        root.bind("<Right>", lambda e: self.go(1))
        root.bind("<Key-s>", lambda e: self.save())
        for k in range(len(CLASSES)):
            root.bind(str(k + 1), lambda e, k=k: self.set_class(k))
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.set_class(0)
        self.load()

    # ---------- photos and labels ----------
    def load(self):
        f = self.files[self.i]
        bgr = cv2.imread(str(f))
        self.rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = self.rgb.shape[:2]
        self.scale = min(self.view_h / h, (self.root.winfo_screenwidth() - 300) / w, 1.0)
        self.photo = ImageTk.PhotoImage(Image.fromarray(self.rgb).resize((round(w * self.scale), round(h * self.scale))))
        self.canvas.config(width=round(w * self.scale), height=round(h * self.scale))
        self.sel, self.changed = None, False
        js = LABELS / (f.stem + ".json")
        if js.exists():
            d = json.loads(js.read_text(encoding="utf-8"))
            self.boxes = [[*b["box"], CLASSES.index(b["class"])] for b in d.get("boxes", []) if b["class"] in CLASSES]
            src = "your saved labels"
        else:
            self.boxes = self.predict()
            self.changed = True
            src = "the models' guess - please check every box"
        self.title.config(text=f"Photo {self.i + 1} of {len(self.files)}:  {f.name}")
        self.msg = f"Loaded {src}."
        self.draw()

    def predict(self):
        self.status.config(text="The models are looking at the photo… (a few seconds)")
        self.root.update()
        try:
            if self.models is None:
                import real_shrimp
                self.models = real_shrimp
            RS = self.models
            rgb, s = self.rgb, 1.0
            h, w = rgb.shape[:2]
            if max(h, w) > 2000:
                s = 2000 / max(h, w)
                rgb = cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
            info = RS.analyse_real(rgb)[4]
            out = [[*(v / s for v in p["box"]), FROM_MODEL.get(p["result"], 0)]
                   for p in info["per_shrimp"] if p.get("box")]
            return [[float(a), float(b), float(c), float(d), int(k)] for a, b, c, d, k in out]
        except Exception as e:  # models missing: start empty
            messagebox.showwarning("Label photos", f"Could not pre-fill boxes ({type(e).__name__}: {e}).\n"
                                                   "You can still draw them yourself.")
            return []

    def predict_again(self):
        if messagebox.askyesno("Label photos", "Replace the boxes on this photo with the models' guess?"):
            self.boxes = self.predict()
            self.sel, self.changed = None, True
            self.msg = "Boxes replaced with the models' guess."
            self.draw()

    def save(self, quiet=False):
        f = self.files[self.i]
        h, w = self.rgb.shape[:2]
        lines, js = [], []
        for x1, y1, x2, y2, k in self.boxes:
            x1, x2 = sorted((max(0, min(w, x1)), max(0, min(w, x2))))
            y1, y2 = sorted((max(0, min(h, y1)), max(0, min(h, y2))))
            if x2 - x1 < 3 or y2 - y1 < 3:
                continue
            lines.append(f"{k} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
            js.append({"class": CLASSES[k], "box": [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)]})
        (LABELS / (f.stem + ".txt")).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        (LABELS / (f.stem + ".json")).write_text(json.dumps(
            {"image": f.name, "width": w, "height": h, "boxes": js,
             "shrimp": sum(b["class"] != "feed" for b in js)}, indent=1), encoding="utf-8")
        self.changed = False
        if not quiet:
            self.msg = f"Saved ✔  ({len(js)} boxes)  →  labels\\{f.stem}.txt"
            self.draw()

    def go(self, step):
        self.save(quiet=True)
        j = self.i + step
        if j >= len(self.files):
            messagebox.showinfo("Label photos", "That was the last photo. All labels are saved.\n"
                                                "You can close this window.")
            return
        self.i = max(0, j)
        self.load()

    def quit(self):
        self.save(quiet=True)
        self.root.destroy()

    # ---------- editing ----------
    def set_class(self, k):
        self.cls = k
        for j, b in enumerate(self.cbtn):
            b.config(relief="sunken" if j == k else "raised", bd=6 if j == k else 3)
        if self.sel is not None:
            self.boxes[self.sel][4] = k
            self.changed = True
            self.msg = f"Box changed to: {CLASSES[k]}"
        self.draw() if hasattr(self, "rgb") else None

    def delete(self):
        if self.sel is not None:
            self.boxes.pop(self.sel)
            self.sel, self.changed = None, True
            self.msg = "Box deleted."
            self.draw()

    def _hit(self, x, y):
        """(box index, corner index or None) under the mouse, smallest box first."""
        cands = []
        for j, (x1, y1, x2, y2, k) in enumerate(self.boxes):
            a = [v * self.scale for v in (x1, y1, x2, y2)]
            for c, (cx, cy) in enumerate(((a[0], a[1]), (a[2], a[1]), (a[0], a[3]), (a[2], a[3]))):
                if j == self.sel and abs(x - cx) < 10 and abs(y - cy) < 10:
                    return j, c
            if a[0] <= x <= a[2] and a[1] <= y <= a[3]:
                cands.append(((a[2] - a[0]) * (a[3] - a[1]), j))
        return (min(cands)[1], None) if cands else (None, None)

    def press(self, e):
        j, corner = self._hit(e.x, e.y)
        if j is None:
            self.sel = None
            self.drag = ("new", e.x, e.y)
        else:
            self.sel = j
            self.drag = ("corner", corner) if corner is not None else ("move", e.x, e.y, list(self.boxes[j]))
        self.draw()

    def motion(self, e):
        if not self.drag:
            return
        s = self.scale
        if self.drag[0] == "new":
            self.draw()
            self.canvas.create_rectangle(self.drag[1], self.drag[2], e.x, e.y, outline=COLORS[self.cls], width=3, dash=(4, 2))
        elif self.drag[0] == "move":
            _, x0, y0, b0 = self.drag
            dx, dy = (e.x - x0) / s, (e.y - y0) / s
            self.boxes[self.sel][:4] = [b0[0] + dx, b0[1] + dy, b0[2] + dx, b0[3] + dy]
            self.changed = True
            self.draw()
        else:
            c = self.drag[1]
            b = self.boxes[self.sel]
            b[0 if c in (0, 2) else 2] = e.x / s
            b[1 if c in (0, 1) else 3] = e.y / s
            self.changed = True
            self.draw()

    def release(self, e):
        if self.drag and self.drag[0] == "new":
            x1, y1, x2, y2 = self.drag[1], self.drag[2], e.x, e.y
            if abs(x2 - x1) > 8 and abs(y2 - y1) > 8:
                s = self.scale
                self.boxes.append([min(x1, x2) / s, min(y1, y2) / s, max(x1, x2) / s, max(y1, y2) / s, self.cls])
                self.sel, self.changed = len(self.boxes) - 1, True
                self.msg = f"New box: {CLASSES[self.cls]}"
        elif self.sel is not None:
            b = self.boxes[self.sel]
            b[0], b[2] = sorted((b[0], b[2]))
            b[1], b[3] = sorted((b[1], b[3]))
        self.drag = None
        self.draw()

    def draw(self):
        cv = self.canvas
        cv.delete("all")
        cv.create_image(0, 0, image=self.photo, anchor="nw")
        s = self.scale
        n = 0
        for j, (x1, y1, x2, y2, k) in enumerate(self.boxes):
            n += k != 6
            wdt = 5 if j == self.sel else 2
            cv.create_rectangle(x1 * s, y1 * s, x2 * s, y2 * s, outline=COLORS[k], width=wdt)
            if k != 6:
                cv.create_rectangle(x1 * s, y1 * s - 18, x1 * s + 9 * len(CLASSES[k]) + 26, y1 * s,
                                    fill=COLORS[k], outline=COLORS[k])
                cv.create_text(x1 * s + 3, y1 * s - 9, text=f"{n} {CLASSES[k]}", anchor="w", fill=TEXT[k],
                               font=("Segoe UI", 9, "bold"))
            if j == self.sel:
                for cx, cy in ((x1, y1), (x2, y1), (x1, y2), (x2, y2)):
                    cv.create_rectangle(cx * s - 5, cy * s - 5, cx * s + 5, cy * s + 5, fill="white", outline="black")
        per = {}
        for b in self.boxes:
            per[CLASSES[b[4]]] = per.get(CLASSES[b[4]], 0) + 1
        self.count.config(text=f"🦐 {n} shrimp on this photo\n" +
                          "\n".join(f"   {c}: {v}" for c, v in per.items()))
        sel = f"   |   Selected: box {self.sel + 1} ({CLASSES[self.boxes[self.sel][4]]})" if self.sel is not None else ""
        self.status.config(text=f"{getattr(self, 'msg', '')}{sel}   |   New boxes get class: {CLASSES[self.cls]}"
                                f"{'   |   not saved yet' if getattr(self, 'changed', False) else ''}")


if __name__ == "__main__":
    root = tk.Tk()
    root.state("zoomed")
    Tool(root)
    root.mainloop()
