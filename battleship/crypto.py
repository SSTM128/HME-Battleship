"""Local Paillier protocol for honest, non-colluding roles.

Each board owner generates a fresh key pair and sends encrypted row prefixes
to an evaluator. The evaluator sees the public coordinate and public key.
Only a re-randomized difference goes back to the owner's result reader.
The game enforces turns and receives one boolean. Local orchestration is
trusted: Python objects in one process do not provide security isolation.
"""

from collections.abc import Callable

from phe import paillier

from .board import Board, Cell, SIZE
from .game import ShotTrace

KEY_BITS = 3072
EncryptedRow = tuple[paillier.EncryptedNumber, ...]


def encrypt_rows(board: Board, public_key: paillier.PaillierPublicKey) -> tuple[EncryptedRow, ...]:
    """Owner-side encoding. Include a leading encrypted zero for column one."""
    rows = []
    for row in range(SIZE):
        count = 0
        prefixes = [public_key.encrypt(0)]
        for col in range(SIZE):
            count += board.is_hit(Cell(row, col))
            prefixes.append(public_key.encrypt(count))
        rows.append(tuple(prefixes))
    return tuple(rows)


def _preview(value: paillier.EncryptedNumber) -> str:
    encoded = format(value.ciphertext(), "x")
    return f"0x{encoded[:10]}…{encoded[-10:]}"


class Evaluator:
    """Ciphertexts carry only the public key. No board or decryption callback."""

    __slots__ = ("_rows", "trace")

    def __init__(self, rows: tuple[EncryptedRow, ...]):
        self._rows = rows
        self.trace: ShotTrace | None = None

    def evaluate(self, target: Cell) -> paillier.EncryptedNumber:
        row = self._rows[target.row]
        through, before = row[target.col + 1], row[target.col]
        result = through - before
        result.obfuscate()
        self.trace = ShotTrace(_preview(through), _preview(before), _preview(result),
                               result.public_key.n.bit_length())
        return result


class ResultReader:
    def __init__(self, key: paillier.PaillierPrivateKey):
        self._key = key

    def read(self, response: paillier.EncryptedNumber) -> bool:
        value = self._key.decrypt(response)
        if value not in (0, 1):
            raise ValueError("Invalid encrypted shot result.")
        return bool(value)


class EncryptedTarget:
    """Route a legal shot between roles for the local game."""

    def __init__(self, evaluator: Evaluator, read: Callable[[paillier.EncryptedNumber], bool]):
        self._evaluator = evaluator
        self._read = read
        self.trace: ShotTrace | None = None

    def is_hit(self, target: Cell) -> bool:
        response = self._evaluator.evaluate(target)
        hit = self._read(response)
        self.trace = self._evaluator.trace
        return hit


def protect(board: Board) -> EncryptedTarget:
    public, private = paillier.generate_paillier_keypair(n_length=KEY_BITS)
    evaluator = Evaluator(encrypt_rows(board, public))
    return EncryptedTarget(evaluator, ResultReader(private).read)
