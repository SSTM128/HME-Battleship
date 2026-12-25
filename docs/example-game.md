# Example game

This is an excerpt from a local run of [main.py](../main.py) with two randomly placed fleets and scripted guesses. Both players used the encrypted backend. Private setup, grid redraws and the middle turns are omitted.

## Opening turns

```text
Player 1 fired at A1   MISS
Player 2 fired at J10   MISS
```

Player 1 tried `K1`, which is outside the board, then repeated `A1`. The game rejected both guesses.

```text
Use a coordinate from A1 to J10.
You already fired at A1.
```

Player 1 kept the turn and chose `A2`.

```text
Player 1 fired at A2   MISS
Player 2 fired at J9   MISS
Player 1 fired at A3   HIT
```

## Final turns

```text
Player 1 fired at F1   MISS
Player 2 fired at E10   MISS
Player 1 fired at F2   HIT
Player 2 fired at E9   MISS
Player 1 fired at F3   HIT

P1 shots   16/16 hits   37 misses     P2 shots   11/16 hits   41 misses

Player 1 wins! All 16 occupied cells hit.
```

The hit at F3 ended the game immediately. Player 1 took 53 valid shots and Player 2 took 52.

[Back to the README](../README.md)
