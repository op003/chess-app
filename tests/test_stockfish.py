"""v1.11: Stockfish 17 UCI bot tests (skipped when the binary is unavailable)."""
import os
import unittest


class StockfishTests(unittest.TestCase):
    def setUp(self):
        from app.engine import sf_bot
        self.sf = sf_bot
        if not sf_bot.available():
            self.skipTest("stockfish17 binary or chess.engine unavailable")

    @classmethod
    def tearDownClass(cls):
        """Terminate the shared UCI engine process so test runs exit cleanly."""
        try:
            from app.engine import sf_bot
            sf_bot._reset_engine()
        except Exception:
            pass

    def test_startpos_returns_legal_move(self):
        import chess
        move, info = self.sf.choose_sf_move(chess.Board(), elo=2000, movetime=0.3)
        self.assertIsNotNone(move)
        self.assertIn(move, chess.Board().legal_moves)
        self.assertEqual(info["engine"], "stockfish17")
        self.assertEqual(info["sf_elo"], 2000)

    def test_elo_clamping(self):
        self.assertEqual(self.sf.clamp_elo(100), 1320.0)
        self.assertEqual(self.sf.clamp_elo(5000), 2850.0)
        self.assertEqual(self.sf.clamp_elo(None), 2000.0)
        self.assertEqual(self.sf.clamp_elo("bad"), 2000.0)

    def test_persistence_and_reuse(self):
        """The engine process is spawned once and reused across calls."""
        import chess
        self.sf.choose_sf_move(chess.Board(), elo=1500, movetime=0.15)
        engine = self.sf._get_engine()
        move, info = self.sf.choose_sf_move(chess.Board(), elo=1500, movetime=0.15)
        self.assertIs(self.sf._get_engine(), engine)
        self.assertIsNotNone(move)
        self.assertLess(info["time"], 3.0)

    def test_via_choose_move_routing(self):
        """ChessBot.choose_move routes stockfish through the UCI engine."""
        import chess
        from app.engine.bot import ChessBot
        bot = ChessBot('stockfish')
        move, info = bot.choose_move(chess.Board(), sf_elo=1800)
        self.assertIsNotNone(move)
        self.assertIn(move, chess.Board().legal_moves)
        self.assertEqual(info.get("engine"), "stockfish17")


if __name__ == '__main__':
    unittest.main()
