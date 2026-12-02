"""
Automated unit tests for Gambit Master Chess Engine & API.
"""
import sys
import os
import unittest
import chess

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.engine.evaluator import Evaluator, EvalWeights
from app.engine.openings import GAMBITS, get_gambit_by_id, find_gambit_continuation
from app.engine.search import SearchEngine
from app.engine.bot import ChessBot, BOT_PERSONALITIES


class TestGambitEngine(unittest.TestCase):
    def test_openings_database(self):
        """Verify gambits exist and have required structure."""
        self.assertGreaterEqual(len(GAMBITS), 10)
        self.assertIn("kings_gambit", GAMBITS)
        self.assertIn("stafford_gambit", GAMBITS)
        self.assertIn("evans_gambit", GAMBITS)

        kg = get_gambit_by_id("kings_gambit")
        self.assertEqual(kg["color"], "white")
        self.assertIn("moves", kg)
        self.assertEqual(kg["moves"][:3], ["e2e4", "e7e5", "f2f4"])

    def test_gambit_continuation(self):
        """Verify book lookup matches moves correctly."""
        # King's gambit initial moves
        moves = ["e2e4", "e7e5"]
        continuation = find_gambit_continuation(moves, preferred_gambit_id="kings_gambit")
        self.assertEqual(continuation, "f2f4")

    def test_evaluator(self):
        """Verify evaluator works and respects piece values and king attack."""
        board = chess.Board()
        evaluator = Evaluator()
        initial_eval = evaluator.evaluate(board)
        # Starting position should be roughly balanced (~0)
        self.assertAlmostEqual(initial_eval, 0, delta=50)

        # White plays e4
        board.push_san("e4")
        e4_eval = evaluator.evaluate(board)
        # White has center control and development advantage
        self.assertGreater(e4_eval, initial_eval)

    def test_search_engine(self):
        """Verify search engine finds legal moves without crashing."""
        board = chess.Board()
        evaluator = Evaluator()
        search = SearchEngine(evaluator)
        best_move, score, stats = search.find_best_move(board, depth=2, max_time=0.5)
        self.assertIsNotNone(best_move)
        self.assertIn(best_move, board.legal_moves)
        self.assertIn("nodes", stats)

    def test_bot_personalities(self):
        """Verify all bot personalities initialize properly."""
        for pid in BOT_PERSONALITIES:
            bot = ChessBot(pid)
            self.assertIsNotNone(bot.name)
            board = chess.Board()
            move, stats = bot.choose_move(board, depth=1, max_time=0.5)
            self.assertIsNotNone(move)
            self.assertIn(move, board.legal_moves)

    def test_fast_claim_draw_gate_matches_can_claim_draw(self):
        """v1.15.1: the halfmove-clock gated draw probe must return the same
        verdict as board.can_claim_draw() in every regime (fresh, repetition,
        fifty-move boundary at 99, and clock >= 100)."""
        from app.engine.search import fast_claim_draw
        cases = [
            chess.Board(),
            chess.Board("r4r2/pp1k2pp/2p1q3/2N4n/8/4PP2/P1PNK1PP/1R5R b - - 1 19"),
            chess.Board("8/8/8/8/8/2n5/8/K5k1 w - - 99 80"),
            chess.Board("8/8/8/8/8/8/8/K5k1 w - - 100 80"),
        ]
        rep = chess.Board()
        for u in ["g1f3", "g8f6", "f3g1", "f6g8", "g1f3", "g8f6", "f3g1", "f6g8"]:
            rep.push_uci(u)
        cases.append(rep)
        for b in cases:
            self.assertEqual(fast_claim_draw(b), b.can_claim_draw(), b.fen())


if __name__ == "__main__":
    unittest.main()
