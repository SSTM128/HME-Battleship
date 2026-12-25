"""Protocol tests use short test keys only. The desktop test uses normal keys."""

import unittest
from unittest.mock import patch
from weakref import ref
import gc

from phe import paillier

from battleship.board import Board, Cell, SIZE, random_fleet
from battleship.crypto import Evaluator, ResultReader, encrypt_rows, protect
from battleship.game import Game


@patch("battleship.crypto.KEY_BITS", 512)
class CryptoTests(unittest.TestCase):
    def test_all_coordinates(self):
        board = Board(random_fleet())
        target = protect(board)
        for row in range(SIZE):
            for col in range(SIZE):
                cell = Cell(row, col)
                with self.subTest(cell=str(cell)):
                    self.assertIs(target.is_hit(cell), board.is_hit(cell))

    def test_ciphertext_only_evaluation(self):
        public, private = paillier.generate_paillier_keypair(n_length=512)
        board = Board(random_fleet())
        rows = encrypt_rows(board, public)
        self.assertTrue(all(isinstance(v, paillier.EncryptedNumber)
                            for row in rows for v in row))
        evaluator = Evaluator(rows)
        cell = Cell.parse("J10")
        first = evaluator.evaluate(cell)
        second = evaluator.evaluate(cell)
        self.assertNotEqual(first.ciphertext(), second.ciphertext())
        reader = ResultReader(private)
        self.assertIs(reader.read(first), board.is_hit(cell))
        self.assertIs(reader.read(second), board.is_hit(cell))
        with self.assertRaises(ValueError):
            reader.read(public.encrypt(2))

    def test_display_matches_actual_ciphertexts(self):
        public, _ = paillier.generate_paillier_keypair(n_length=512)
        rows = encrypt_rows(Board(random_fleet()), public)
        evaluator = Evaluator(rows)
        for label in ("A1", "C4", "J10"):
            cell = Cell.parse(label)
            row = rows[cell.row]
            reply = evaluator.evaluate(cell)
            trace = evaluator.trace
            self.assertEqual(trace.key_bits, public.n.bit_length())
            for preview, source in ((trace.through, row[cell.col + 1]),
                                    (trace.before, row[cell.col]), (trace.reply, reply)):
                digits = hex(source.ciphertext())
                self.assertEqual(preview, digits[:12] + "…" + digits[-10:])
            evaluator.evaluate(cell)
            self.assertEqual(trace.through, evaluator.trace.through)
            self.assertEqual(trace.before, evaluator.trace.before)
            self.assertNotEqual(trace.reply, evaluator.trace.reply)

    def test_independent_keys_and_no_retained_board(self):
        board = Board(random_fleet())
        original = ref(board)
        a, b = protect(board), protect(board)
        del board
        gc.collect()
        self.assertIsNone(original())
        cell = Cell.parse("A1")
        with self.assertRaises(ValueError):
            a._read(b._evaluator.evaluate(cell))

    def test_only_one_decryption_per_legal_shot(self):
        a, b = protect(Board(random_fleet())), protect(Board(random_fleet()))
        game = Game(a, b)
        decrypt = paillier.PaillierPrivateKey.decrypt
        with patch.object(paillier.PaillierPrivateKey, "decrypt", autospec=True,
                          side_effect=decrypt) as calls:
            with patch.object(Board, "is_hit", side_effect=AssertionError("Plaintext lookup")):
                game.fire("J10")
                game.fire("J10")
                for guess in ("J10", "K10", "A0"):
                    with self.assertRaises(ValueError):
                        game.fire(guess)
                self.assertEqual(calls.call_count, 2)
                self.assertEqual(game.turn, 1)
