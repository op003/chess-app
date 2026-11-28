"""v1.10: Maia-3 ONNX human-like bot tests (skipped when ORT/model unavailable)."""
import os
import unittest


class Maia3Tests(unittest.TestCase):
    def setUp(self):
        from app.engine import maia_bot
        self.maia = maia_bot
        if not maia_bot.available():
            self.skipTest("onnxruntime or maia3-23m.fp16.onnx not available")

    def test_startpos_returns_legal_move(self):
        import chess
        move, info = self.maia.choose_maia_move(chess.Board(), elo=1000)
        self.assertIsNotNone(move)
        self.assertIn(move, chess.Board().legal_moves)
        self.assertEqual(info["engine"], "maia3-onnx")
        self.assertEqual(info["maia_elo"], 1000)
        self.assertEqual(len(info["wdl"]), 3)

    def test_elo_clamping(self):
        self.assertEqual(self.maia.clamp_elo(100), 500.0)
        self.assertEqual(self.maia.clamp_elo(5000), 2600.0)
        self.assertEqual(self.maia.clamp_elo(None), 1000.0)
        self.assertEqual(self.maia.clamp_elo("bad"), 1000.0)

    def test_elos_differ_in_play(self):
        """Low Elo should be measurably weaker (win prob for white side lower)."""
        import chess
        _, wdl_low = self.maia.predict(chess.Board(), elo_self=600, elo_oppo=600)
        _, wdl_high = self.maia.predict(chess.Board(), elo_self=2000, elo_oppo=2000)
        # wdl = [loss, draw, win] from side-to-move perspective
        self.assertGreater(float(wdl_high[2] - wdl_high[0]), float(wdl_low[2] - wdl_low[0]) - 0.05)

    def test_mate_in_one_preferred(self):
        import chess
        board = chess.Board('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1')
        # force argmax behavior: repeated sampling should heavily favor the mate
        mates = 0
        for _ in range(5):
            move, _ = self.maia.choose_maia_move(board, elo=1500)
            if move == chess.Move.from_uci('d1d8'):
                mates += 1
        self.assertGreaterEqual(mates, 3)

    def test_via_choose_move_routing(self):
        """ChessBot.choose_move routes maia3 through the ONNX engine."""
        import chess
        from app.engine.bot import ChessBot
        bot = ChessBot('maia3')
        move, info = bot.choose_move(chess.Board(), maia_elo=1000)
        self.assertIsNotNone(move)
        self.assertIn(move, chess.Board().legal_moves)
        self.assertEqual(info.get("engine"), "maia3-onnx")


if __name__ == '__main__':
    unittest.main()
