"""CustomTkinter desktop client for the local game."""

from concurrent.futures import ThreadPoolExecutor
from tkinter import messagebox

import customtkinter as ctk

from .board import Board, Cell, FLEET, Ship, TOTAL, occupied_cells, random_fleet
from .crypto import protect
from .game import Game
from .grid import CORAL, INK, MINT, MUTED, OceanGrid, PANEL, SEA
from .shot_panel import ShotPanel

WHITE = "#f0f7ff"


def label(parent, text, size=15, color=WHITE, bold=False):
    return ctk.CTkLabel(parent, text=text, text_color=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))


def button(parent, text, command, primary=False):
    return ctk.CTkButton(parent, text=text, command=command, height=38, width=115,
                         font=("Segoe UI", 14, "bold"), corner_radius=8,
                         fg_color=MINT if primary else SEA,
                         hover_color="#85efd6" if primary else "#315773",
                         text_color=INK if primary else WHITE)


class Deployment(ctk.CTkFrame):
    def __init__(self, parent, player, finish):
        super().__init__(parent, fg_color=PANEL)
        self.ships = []
        self.finish = finish
        tools = ctk.CTkFrame(self, width=300, fg_color="transparent")
        tools.pack(side="right", padx=26, fill="y")
        label(tools, f"PLAYER {player}    /    PRIVATE SETUP", 13, MINT, True).pack(anchor="w", pady=(28, 6))
        label(tools, "Place your fleet", 26, bold=True).pack(anchor="w")
        self.progress = label(tools, "", 16)
        self.progress.pack(anchor="w", pady=(16, 4))
        self.direction = ctk.CTkSegmentedButton(
            tools, values=["Right", "Down"], height=36, width=262,
            selected_color="#226d73", selected_hover_color="#278589",
            unselected_color=SEA, fg_color=SEA)
        self.direction.set("Right")
        self.direction.pack(fill="x", pady=6)
        self.hint = label(tools, "", 14, MUTED)
        self.hint.pack(anchor="w", pady=(0, 14))
        actions = ctk.CTkFrame(tools, fg_color="transparent")
        actions.pack(fill="x")
        button(actions, "Randomize", self.shuffle).pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.undo_button = button(actions, "Undo", self.undo)
        self.undo_button.pack(side="left", expand=True, fill="x", padx=(5, 0))
        self.ready = button(tools, "Confirm fleet", self.confirm, True)
        self.ready.pack(side="bottom", fill="x", pady=26)
        self.ocean = OceanGrid(self, self.place_ship, self.preview)
        self.ocean.pack(fill="both", expand=True, padx=14, pady=14)
        self.refresh()

    def candidate(self, start):
        offset = FLEET[len(self.ships)] - 1
        down = self.direction.get() == "Down"
        end = Cell(start.row + (offset if down else 0), start.col + (0 if down else offset))
        ship = Ship(start, end)
        occupied_cells(self.ships + [ship])
        return ship

    def preview(self, start):
        try:
            return {cell: "#388e91" for cell in self.candidate(start).cells()}
        except ValueError:
            return {start: CORAL}

    def place_ship(self, start):
        try:
            self.ships.append(self.candidate(start))
        except ValueError:
            self.hint.configure(text="Choose open cells inside the grid.", text_color=CORAL)
            return
        self.refresh()

    def shuffle(self):
        self.ships = random_fleet()
        self.refresh()

    def undo(self):
        self.ships.pop()
        self.refresh()

    def refresh(self):
        n = len(self.ships)
        done = n == len(FLEET)
        self.progress.configure(text="All five ships placed" if done else
                                f"Ship {n+1} of {len(FLEET)}    /    {FLEET[n]} cells")
        self.hint.configure(text="Confirm or adjust your fleet." if done else
                            "Click the first cell of your ship.", text_color=MUTED)
        self.undo_button.configure(state="normal" if n else "disabled")
        self.direction.configure(state="disabled" if done else "normal")
        self.ready.configure(state="normal" if done else "disabled", fg_color=MINT if done else SEA)
        self.ocean.refresh({c: "ship" for c in occupied_cells(self.ships)}, not done)

    def confirm(self):
        board = Board(self.ships)
        self.ships.clear()
        self.ocean.refresh({}, False)
        self.finish(board)


class Match(ctk.CTkFrame):
    def __init__(self, parent, game, restart):
        super().__init__(parent, fg_color="transparent")
        self.game = game
        self.details = ShotPanel(self)
        self.status = label(self, "", 23, bold=True)
        self.status.pack()
        self.result = label(self, "Click a cell to fire.    X = hit     • = miss", 15, MUTED)
        self.result.pack(pady=(3, 10))
        self.panels = {}
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="both", expand=True)
        row.columnconfigure((0, 1), weight=1, uniform="boards")
        row.rowconfigure(0, weight=1)
        for p in (1, 2):
            panel = ctk.CTkFrame(row, fg_color=PANEL, border_width=2)
            panel.grid(row=0, column=p-1, sticky="nsew", padx=5)
            title = label(panel, "", 15, bold=True)
            title.pack(pady=(12, 0))
            ocean = OceanGrid(panel, self.fire)
            ocean.pack(fill="both", expand=True, padx=10, pady=10)
            self.panels[p] = panel, title, ocean
        self.again = button(self, "Play again", restart, True)
        self.refresh()

    def fire(self, cell):
        player = self.game.turn
        try:
            hit = self.game.fire(str(cell))
        except ValueError as error:
            self.result.configure(text=str(error), text_color=CORAL)
            return
        self.result.configure(text=f"Player {player} fired at {cell}    /    {'HIT' if hit else 'MISS'}",
                              text_color=CORAL if hit else MUTED)
        self.details.display(self.game.last_shot)
        self.refresh()

    def refresh(self):
        if self.game.winner:
            self.status.configure(text=f"Player {self.game.winner} wins!", text_color=MINT)
            self.again.pack(pady=(10, 0))
        else:
            self.status.configure(text=f"Player {self.game.turn}, choose a target")
        for player, (panel, title, ocean) in self.panels.items():
            active = self.game.turn == player and not self.game.winner
            shots = self.game.history(player)
            hits = self.game.hits(player)
            panel.configure(border_color=MINT if active else PANEL)
            title.configure(text=f"Player {player} shots     {hits}/{TOTAL} hits    {len(shots)-hits} misses",
                            text_color=MINT if active else WHITE)
            ocean.refresh({c: "hit" if hit else "miss" for c, hit in shots.items()}, active)


class App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=INK)
        self.title("Battleship | Local game")
        self.geometry("960x640")
        self.minsize(740, 520)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(16, 12))
        label(header, "BATTLESHIP", 22, MINT, True).pack(side="left")
        label(header, "LOCAL   /   2 PLAYERS", 12, MUTED, True).pack(side="left", padx=18)
        button(header, "New game", self.reset).pack(side="right")
        self.details_button = button(header, "Shot details", self.toggle_details)
        self.details_button.pack(side="right", padx=(0, 10))
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.screen = None
        self.start()

    def destroy(self):
        self.worker.shutdown(wait=False, cancel_futures=True)
        super().destroy()

    def show(self, screen):
        if self.screen:
            self.screen.destroy()
        self.screen = screen
        self.details_button.configure(state="normal" if isinstance(screen, Match) else "disabled")
        screen.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def toggle_details(self):
        if isinstance(self.screen, Match):
            self.screen.details.toggle()

    def reset(self):
        if messagebox.askyesno("New game", "Discard this game and start over?", parent=self):
            self.start()

    def start(self):
        self.boards = []
        self.handoff(1)

    def handoff(self, player):
        screen = ctk.CTkFrame(self, fg_color=PANEL)
        center = ctk.CTkFrame(screen, fg_color="transparent")
        center.place(relx=.5, rely=.5, anchor="center")
        label(center, "PRIVATE SETUP", 14, MINT, True).pack()
        label(center, f"Player {player}", 38, bold=True).pack(pady=10)
        label(center, f"Ask Player {3-player} to look away while you place your ships.", 16, MUTED).pack()
        button(center, "Place fleet", lambda: self.show(Deployment(self, player, self.submit)), True).pack(pady=24)
        self.show(screen)

    def submit(self, board):
        waiting = ctk.CTkFrame(self, fg_color=PANEL)
        label(waiting, "Generating keys and encrypting the fleet…", 20, MINT, True).place(
            relx=.5, rely=.5, anchor="center")
        self.show(waiting)
        task = self.worker.submit(protect, board)
        self.after(60, self.check_setup, waiting, task)

    def check_setup(self, waiting, task):
        # Ignore an old result if New game was pressed during encryption.
        if self.screen is not waiting:
            task.cancel()
            return
        if not task.done():
            self.after(60, self.check_setup, waiting, task)
            return
        if task.exception() is not None:
            messagebox.showerror("Setup failed", "Could not encrypt the fleet. Please place it again.",
                                 parent=self)
            self.handoff(len(self.boards) + 1)
            return
        self.boards.append(task.result())
        if len(self.boards) == 1:
            self.handoff(2)
        else:
            self.show(Match(self, Game(*self.boards), self.start))
            self.boards = []
