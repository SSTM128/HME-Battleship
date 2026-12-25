"""Non-modal, read-only explanation of the latest accepted shot."""

import tkinter as tk

from .board import ROWS
from .game import Shot
from .grid import CORAL, MINT, SEA


class ShotPanel(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent, bg=SEA)
        self.withdraw()
        self.owner = parent.winfo_toplevel()
        self.transient(self.owner)
        self.title("Shot details")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.withdraw)
        self.bind("<Escape>", lambda _: self.withdraw())
        try:
            self.attributes("-alpha", .93)
        except tk.TclError:
            pass  # Some window managers do not support transparency.

        def line(text="", size=10, color="#eff6ff", bold=False, mono=False, top=0):
            font = ("Consolas" if mono else "Segoe UI", size, "bold" if bold else "normal")
            widget = tk.Label(self, text=text, font=font, fg=color, bg=SEA,
                              anchor="w", justify="left", borderwidth=0)
            widget.pack(fill="x", padx=18, pady=(top, 0))
            return widget

        self.heading = line("Waiting for a shot", 15, bold=True, top=10)
        line("01    PLAYER  →  ARBITER", 9, MINT, True, top=8)
        self.request = line("Select a cell on the active grid.")
        self.coordinate = line("Only the coordinate is sent.", mono=True)
        self.arbiter = line("02    ARBITER   /   PAILLIER", 9, MINT, True, top=8)
        self.operation = line("Subtract encrypted running counts", 11, bold=True)
        self.operands = line("A   Through cell   —\nB   Before cell    —", 10, mono=True, top=4)
        self.explanation = line("Each count includes all occupied cells\nthrough that column in the same row.")
        line("Encrypted difference = A × B⁻¹ mod n²", 10, bold=True, top=4)
        line("03    ARBITER  →  BOARD OWNER", 9, MINT, True, top=8)
        line("The arbiter re-randomizes the difference and sends")
        self.reply = line("—", 11, mono=True)
        line("All three ciphertexts show the first and last 10 hex digits.", 9, "#c3d3df")
        line("04    DECRYPT  →  MARK GRID", 9, MINT, True, top=8)
        self.reader = line("The owner decrypts only the difference.")
        self.mark = line("1 = HIT     0 = MISS", 12, bold=True)
        line("Drag the title bar to move  ·  Esc to hide", 9, "#c3d3df").pack_configure(pady=(8, 10))

    def toggle(self):
        if self.state() != "withdrawn":
            self.withdraw()
            return
        self.update_idletasks()
        x = self.owner.winfo_rootx() + self.owner.winfo_width() - self.winfo_reqwidth() - 24
        y = self.owner.winfo_rooty() + self.owner.details_button.winfo_height() + 60
        self.geometry(f"+{max(0, x)}+{max(0, min(y, self.winfo_screenheight()-self.winfo_reqheight()-65))}")
        self.deiconify()
        self.lift()
        self.focus_set()

    def display(self, shot: Shot):
        cell = shot.cell
        row = ROWS[cell.row]
        previous = f"{row}{cell.col}" if cell.col else "start"
        self.heading.configure(text=f"Player {shot.player}   /   {cell}")
        self.request.configure(text=f"Player {shot.player} sends {cell} to target Player {3-shot.player}.")
        self.coordinate.configure(text=f"Received {cell}  →  row {row}, column {cell.col+1}")
        if shot.trace:
            trace = shot.trace
            self.arbiter.configure(text=f"02    ARBITER   /   PAILLIER   /   {trace.key_bits}-BIT PUBLIC KEY")
            right = f"Enc(count to {previous})" if cell.col else "Enc(0)"
            self.operation.configure(text=f"Enc(count to {cell}) − {right}")
            self.operands.configure(text=f"A   {str(cell):<5}  {trace.through}\nB   {previous:<5}  {trace.before}")
            self.explanation.configure(text=(
                "The row starts with an encrypted zero.\nThe difference isolates the first cell."
                if not cell.col else
                f"Both counts start at {row}1. Subtracting removes\nevery cell before {cell} without decrypting either count."
            ))
            self.reply.configure(text=trace.reply)
            self.reader.configure(text=f"Player {3-shot.player} decrypts only the reply.  1 = HIT, 0 = MISS")
        self.mark.configure(text=f"{int(shot.hit)}  →  {'HIT   ×' if shot.hit else 'MISS   •'}    {cell} on Player {shot.player}’s grid",
                            fg=CORAL if shot.hit else "#e0efff")
