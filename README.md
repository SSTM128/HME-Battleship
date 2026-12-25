# Two-player Battleship with homomorphic encryption

Two people play on one computer. Each player places a fleet in private, then both players take turns firing at the other board. The arbiter checks each shot using encrypted data. Only the result of that shot is decrypted.

[Example game](docs/example-game.md) · [Assignment](ASSIGNMENT.md) · [Encryption code](battleship/crypto.py)

## Install and run

Use Python 3.10 or later with Tkinter. We tested the game on Windows with Python 3.13.7. Open PowerShell in the folder containing `pyproject.toml` and run these commands once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install phe==1.5.0 customtkinter==5.2.2 gmpy2==2.2.1
```

Double-click **Play.cmd** to open the desktop game, or run it from PowerShell.

```powershell
.\.venv\Scripts\python.exe gui.py
```

For the console version, run the following command.

```powershell
.\.venv\Scripts\python.exe main.py
```

Both versions use the same rules and encryption code. The top-level [game.py](game.py) is the original one-ship classroom demo.

## Play a round

1. Player 1 clicks **Place fleet** while Player 2 looks away. Choose **Right** or **Down**, then click the first cell of each ship. **Undo** removes the last ship. **Randomize** replaces the whole fleet.
2. Click **Confirm fleet**. The game takes a few seconds to generate keys and encrypt the board. Player 2 then sets up in private.
3. Player 1 fires first. Click a cell on the highlighted grid. Each grid shows the shots that player has taken. A cross means **HIT**, a dot means **MISS**, and a blank cell is untried.
4. After each valid shot, the turn passes to the other player, even after a hit. The first player to hit all 16 occupied cells wins immediately.

Each board has 10 rows (A–J) and 10 columns (1–10). The five ships have lengths **5, 4, 3, 2 and 2**. Ships must be straight, horizontal or vertical, and entirely on the board. They can touch but cannot overlap. An invalid guess or a repeat by the same player costs no turn.

In the console, enter both ends of a ship, such as `A1 A5`, or type `Random`. Type `Ready` to confirm, enter a coordinate such as `C4` to fire, and use `Q` to quit.

## See what happens to a shot

Open **Shot details** beside **New game** during a desktop match. Try a shot in column 1, then a shot in another column on your next turn. Watch how the second input changes from an encrypted zero to the encrypted count for the previous column.

The panel shows the latest valid shot, both inputs to the calculation, the encrypted reply and the final result. Each ciphertext preview shows the first and last 10 hexadecimal digits of the actual value. You can drag the panel by its title bar or press **Esc** to hide it.

### Why subtraction works

For each row, the board owner counts occupied cells from left to right. The count starts at zero and increases by one whenever a cell contains part of a ship. The owner encrypts each count separately, including the starting zero. That gives 11 encrypted values per row.

Here is a made-up example to show what the numbers mean. The arbiter only receives the encrypted counts.

| Row A | Start | A1 | A2 | A3 | A4 |
|---|---:|---:|---:|---:|---:|
| Occupied | — | No | Yes | Yes | No |
| Running count | 0 | 0 | 1 | 2 | 2 |

For **A3**, the count goes from 1 to 2. The difference is 1, so the shot hits. For **A4**, the count stays at 2. The difference is 0, so the shot misses.

Paillier lets the arbiter calculate that difference while both counts stay encrypted. For a shot at A3, the calculation is `Enc(count through A3) − Enc(count through A2)`. The [evaluator](battleship/crypto.py) uses the subtraction operation in the `phe` library. It then calls `obfuscate()` to give the encrypted answer fresh randomness without changing its value.

### Who knows what

Suppose Player 1 fires at Player 2.

| Role | What happens |
|---|---|
| Player 2, the board owner | During setup, Player 2 generates a fresh 3072-bit Paillier key pair. The owner uses the public key to encrypt the running counts and keeps the private key in the result reader. |
| Player 1, the shooter | Selects a coordinate. The game checks the turn, bounds and shot history before passing the coordinate in plain text to the arbiter. |
| Arbiter | Receives Player 2’s encrypted counts and public key. It selects two counts, subtracts them and sends one re-randomized ciphertext to Player 2’s result reader. It has no private key or plaintext board. |
| Player 2’s result reader | Decrypts only the reply. It accepts 1 for a hit or 0 for a miss and rejects any other value. |
| Both players | See the shot, its outcome and the score. The desktop panel also shows shortened ciphertexts. It never displays the private key or the underlying counts. |

When Player 2 fires, the roles reverse. The two boards use independent key pairs.

## Trust and limitations

This is a local **honest-but-curious** simulation. We assume the players and arbiter follow the rules and keep their roles separate. The game controls which shots can be sent. We trust the arbiter to evaluate the requested cell and the owner’s reader to report the correct answer. The program checks fleet placement locally, but it provides no cryptographic proof that a player used a valid fleet or reported a result honestly.

All roles run in one Python process. Someone who can inspect memory or change the program could access private data. There is no network isolation. Keep setup private and avoid recording the terminal during placement because scrollback may retain earlier screens. Public shot history naturally reveals more of the board as the game progresses.

## Run the tests

From the project folder, run the following command in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The desktop test opens a window and plays a match automatically. Leave the window alone until it closes.

- [Game tests](tests/test_local.py) cover fleet placement, invalid and repeated guesses, turns, scoring and victory.
- [Encryption](tests/test_crypto.py) compares all 100 encrypted shot results with a plaintext board and checks key separation, ciphertext previews and the number of decryptions.
- [Desktop playthrough](tests/test_gui.py) checks setup, the shot panel, a full game and replay.
- [Classroom demo](tests/test_game.py) checks the original one-ship example.

Some automated tests use smaller keys for speed. The playable game and the desktop playthrough use 3072-bit keys.
