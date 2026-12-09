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

    def test_path_repetition_counters_are_path_scoped(self):
        """v1.15.2: the search's repetition counters must fully unwind after a
        search (no leakage across calls), and the winning side must still see
        progress (repetition=draw never inflates a winning eval)."""
        se = SearchEngine(Evaluator())
        board = chess.Board("k7/8/8/8/8/8/8/KQ6 w - - 0 1")  # K+Q vs K: white winning
        for _ in range(2):
            mv, score, stats = se.find_best_move(board, depth=4, max_time=2.0)
            self.assertIsNotNone(mv)
            self.assertGreater(score, 0)
            self.assertEqual(sum(se.path_counts.values()), 0)

    def test_repetition_history_breaks_check_shuffles(self):
        """v1.15.3: real-game repetition must be visible to the search.
        (a) Winning side: a move returning to an already-twice-seen position
        (third occurrence = opponent claims a draw) scores 0 and is avoided.
        (b) Losing side: the same transposing move IS chosen (draw > losing)."""
        # (a) white is winning; Qa2-position was already seen TWICE (cycle x2)
        se = SearchEngine(Evaluator())
        hist_board = chess.Board("k7/8/8/8/8/8/8/KQ6 w - - 0 1")
        for u in ["b1a2", "a8b8", "a2b1", "b8a8", "b1a2", "a8b8", "a2b1", "b8a8"]:
            hist_board.push_uci(u)
        mv, score, stats = se.find_best_move(hist_board, depth=4, max_time=5.0)
        self.assertIsNotNone(mv)
        self.assertNotEqual(mv.uci(), "b1a2")     # never hands the opponent a claimable draw
        self.assertGreater(score, 0)              # still playing for the win

        # (b) black is a bare king vs R+K (losing); the king-shuffle position
        # was already seen TWICE -> Kh8 returns to it = draw(0) beats losing eval
        se2 = SearchEngine(Evaluator())
        losing = chess.Board("6k1/8/8/8/8/8/8/R5K1 b - - 0 1")
        for u in ["g8h8", "a1b1", "h8g8", "b1a1", "g8h8", "a1b1", "h8g8", "b1a1"]:
            losing.push_uci(u)
        mv2, score2, _ = se2.find_best_move(losing, depth=4, max_time=5.0)
        self.assertIsNotNone(mv2)
        self.assertEqual(mv2.uci(), "g8h8")       # Kh8 -> twice-seen position = draw(0) beats losing eval
        self.assertEqual(score2, 0)

    def test_search_board_receives_game_history(self):
        """v1.15.3: choose_move must hand the search a board WITH the game stack
        when the provided UCI history reproduces the position (API sends FEN only)."""
        bot = ChessBot("trained")
        board = chess.Board("k7/8/8/8/8/8/8/KQ6 w - - 0 1")
        hist = ["b1a2", "a8b8", "a2b1", "b8a8"]
        for u in hist:
            board.push_uci(u)
        bot.search_engine = SearchEngine(bot.evaluator)
        captured = {}
        orig = bot.search_engine.find_best_move

        def spy(b, depth, max_time):
            captured["stack_len"] = len(b.move_stack)
            return orig(b, depth=depth, max_time=max_time)

        bot.search_engine.find_best_move = spy
        mv, info = bot.choose_move(board, depth=2, max_time=2.0, move_history=hist + ["b1a2", "a8b8", "a2b1", "b8a8"])
        self.assertGreater(captured["stack_len"], 0)  # real stack reached the search


if __name__ == "__main__":
    unittest.main()
