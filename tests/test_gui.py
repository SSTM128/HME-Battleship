"""Exercise real Tk widgets on a desktop with a display."""

import time
import unittest
from tkinter import TclError

from battleship.gui import App, Deployment, Match
from battleship.board import Cell
from battleship.crypto import EncryptedTarget


class DesktopTests(unittest.TestCase):
    def test_full_match(self):
        try:
            app = App()
        except TclError as exc:
            if "display" in str(exc):
                self.skipTest(str(exc))
            raise
        self.addCleanup(app.destroy)
        app.geometry("740x520")
        app.update()

        def click(grid, coord):
            cell = Cell.parse(coord)
            size, x, y = grid.layout()
            point = dict(x=x + cell.col * size + size // 2, y=y + cell.row * size + size // 2)
            grid.event_generate("<Motion>", **point)
            grid.event_generate("<Button-1>", **point)
            app.update()

        for p in (1, 2):
            self.assertNotIsInstance(app.screen, Deployment)
            app.screen.winfo_children()[0].winfo_children()[-1].invoke()
            app.update()
            setup = app.screen
            self.assertIsInstance(setup, Deployment)
            self.assertGreater(setup.ocean.layout()[0], 20)
            self.assertLess(setup.undo_button.winfo_rooty() + setup.undo_button.winfo_height(),
                            setup.ready.winfo_rooty())
            click(setup.ocean, "J10")
            self.assertFalse(setup.ships)
            setup.direction.set("Down")
            click(setup.ocean, "A1")
            self.assertEqual(setup.ships[0].end, Cell.parse("E1"))
            setup.shuffle()
            for _ in range(5):
                setup.undo_button.invoke()
            setup.direction.set("Right")
            for row in "ABCDE":
                click(setup.ocean, row + "1")
            setup.ready.invoke()
            waiting = app.screen
            deadline = time.monotonic() + 90
            while app.screen is waiting:
                self.assertLess(time.monotonic(), deadline)
                app.update()
                time.sleep(.01)
            if p == 1:
                self.assertIsInstance(app.boards[0], EncryptedTarget)

        match = app.screen
        self.assertIsInstance(match, Match)
        self.assertTrue(all(isinstance(t, EncryptedTarget) for t in match.game._targets.values()))
        one, two = (match.panels[p][2] for p in (1, 2))
        panel = match.details
        app.details_button.invoke()
        app.update()
        self.assertTrue(panel.winfo_viewable())
        self.assertIn("Waiting", panel.heading.cget("text"))
        click(two, "A1")
        self.assertFalse(match.game.history(1))
        for i, coord in enumerate("A1 A2 A3 A4 A5 B1 B2 B3 B4 C1 C2 C3 D1 D2 E1 E2".split()):
            if i:
                last = match.game.last_shot
                click(one, "A1")
                self.assertIs(match.game.last_shot, last)
                self.assertEqual(match.game.turn, 1)
            click(one, coord)
            self.assertIn("HIT", panel.mark.cget("text"))
            trace = match.game.last_shot.trace
            self.assertIn(trace.through, panel.operands.cget("text"))
            self.assertIn(trace.before, panel.operands.cget("text"))
            self.assertIn("3072", panel.arbiter.cget("text"))
            self.assertLess(panel.winfo_reqheight(), panel.winfo_screenheight() - 60)
            self.assertEqual(panel.reply.cget("text"), match.game.last_shot.response_preview)
            self.assertRegex(panel.reply.cget("text"), r"^0x[0-9a-f]{10}…[0-9a-f]{10}$")
            if i == 0:
                self.assertIn("zero", panel.explanation.cget("text"))
                app.details_button.invoke()
                self.assertEqual(panel.state(), "withdrawn")
            if i == 1:
                self.assertIn("count to A1", panel.operation.cget("text"))
            if i < 15:
                click(two, "FG"[i // 10] + str(i % 10 + 1))
                if i == 0:
                    app.details_button.invoke()
                    app.update()
                self.assertIn("MISS", panel.mark.cget("text"))
                self.assertIn(match.game.last_shot.trace.through, panel.operands.cget("text"))
                self.assertIn("Player 2", panel.request.cget("text"))
        self.assertEqual(match.game.winner, 1)
        self.assertFalse(one.active or two.active)
        match.again.invoke()
        self.assertFalse(panel.winfo_exists())
        self.assertNotIsInstance(app.screen, Match)
        self.assertFalse(app.boards)
