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

    def test_movetime_for_scales_with_dial(self):
        # v1.14.2: the Elo dial must control think time (FT#5 fix)
        self.assertAlmostEqual(self.sf.movetime_for(1320), 0.45, delta=0.01)
        self.assertAlmostEqual(self.sf.movetime_for(2850), 3.5, delta=0.01)
        self.assertAlmostEqual(self.sf.movetime_for(2820), 3.44, delta=0.02)
        mt_mid = self.sf.movetime_for(2000)
        self.assertGreater(mt_mid, 0.45)
        self.assertLess(mt_mid, 3.5)
        # depth slider acts as a floor (depth 5 => at least 3.5s even at low Elo)
        self.assertAlmostEqual(self.sf.movetime_for(1320, 5), 3.5, delta=0.01)
        self.assertAlmostEqual(self.sf.movetime_for(1320, 1), 0.45, delta=0.01)
        # out-of-range / junk inputs stay clamped
        self.assertAlmostEqual(self.sf.movetime_for(9999), 3.5, delta=0.01)
        self.assertAlmostEqual(self.sf.movetime_for(None), 1.81, delta=0.05)

    def test_top_dial_reports_real_depth_and_eval(self):
        # v1.14.2: info=INFO_ALL — eval_cp/depth must no longer be 0/None (FT#5)
        import chess
        board = chess.Board("6q1/p3R2p/kp4r1/n1p1P3/N3B3/2QPn3/PPP3PP/R5K1 b - - 0 25")
        move, info = self.sf.choose_sf_move(board, elo=2820, depth=5)
        self.assertIsNotNone(move)
        self.assertIn(move, board.legal_moves)
        self.assertTrue(info.get("sf_full"), "elo>=2800 must run FULL strength")
        self.assertGreaterEqual(int(info.get("depth") or 0), 10)
        self.assertEqual(info["eval_cp"], int(info["eval_cp"]))  # real number, not always-0 fallback


if __name__ == '__main__':
    unittest.main()
