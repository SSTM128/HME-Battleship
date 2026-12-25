"""Resizable coordinate grid shared by deployment and firing screens."""

import tkinter as tk

from .board import Cell, ROWS, SIZE

PANEL = "#533061"
SEA = "#2D3842"
MINT = "#C3E73E"
CORAL = "#db8272"
MUTED = "#73a0c0"
INK = "#533061"


class OceanGrid(tk.Canvas):
    def __init__(self, parent, select, preview=None):
        super().__init__(parent, width=1, height=1, bg=PANEL, highlightthickness=0)
        self.select = select
        self.preview = preview
        self.marks = {}
        self.active = True
        self.hover = None
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Motion>", self.motion)
        self.bind("<Leave>", lambda event: self.highlight(None))
        self.bind("<Button-1>", self.click)

    def layout(self):
        w, h = self.winfo_width(), self.winfo_height()
        step = max(1, min(w, h) // (SIZE + 1))
        return step, (w - step * (SIZE - 1)) // 2, (h - step * (SIZE - 1)) // 2

    def locate(self, event):
        step, left, top = self.layout()
        r, c = (event.y - top) // step, (event.x - left) // step
        if self.active and 0 <= r < SIZE and 0 <= c < SIZE:
            return Cell(r, c)
        return None

    def click(self, event):
        cell = self.locate(event)
        if cell is not None:
            self.select(cell)

    def motion(self, event):
        self.highlight(self.locate(event))

    def highlight(self, cell):
        if cell != self.hover:
            self.hover = cell
            self.configure(cursor="hand2" if cell else "")
            self.draw()

    def refresh(self, marks, active=True):
        self.marks = marks
        self.active = active
        self.hover = None
        self.configure(cursor="")
        self.draw()

    def draw(self):
        self.delete("all")
        step, left, top = self.layout()
        font = ("Segoe UI", -max(10, step // 3), "bold")
        for i, letter in enumerate(ROWS):
            offset = i * step + step / 2
            self.create_text(left + offset, top - step / 2, text=i + 1, fill=MUTED, font=font)
            self.create_text(left - step / 2, top + offset, text=letter, fill=MUTED, font=font)
        preview = {}
        if self.hover:
            preview = self.preview(self.hover) if self.preview else {self.hover: "#346c83"}
        for r in range(SIZE):
            for c in range(SIZE):
                cell = Cell(r, c)
                x, y = left + c * step, top + r * step
                mark = self.marks.get(cell)
                color = {"ship": MINT, "hit": CORAL, "miss": "#172f43"}.get(mark, SEA)
                if mark not in ("hit", "miss"):
                    color = preview.get(cell, color)
                self.create_rectangle(x+1, y+1, x+step-1, y+step-1, fill=color, outline="")
                if mark == "hit":
                    a, b = step * .31, step * .69
                    self.create_line(x+a, y+a, x+b, y+b, fill=INK, width=3)
                    self.create_line(x+b, y+a, x+a, y+b, fill=INK, width=3)
                elif mark == "miss":
                    a, b = step * .40, step * .60
                    self.create_oval(x+a, y+a, x+b, y+b, fill=MUTED, outline="")
