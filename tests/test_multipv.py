"""v1.23: /api/analysis/lines — Multi-PV (Stockfish 17) + top-human lines (Maia-3).

Additive endpoint: /api/bot/move and all existing clients must be untouched.
"""
import unittest

import chess

from fastapi.testclient import TestClient

from app.server import app


def _client() -> TestClient:
    return TestClient(app)


class StockfishLinesTest(unittest.TestCase):
    FEN_START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

    def setUp(self):
        from app.engine.sf_bot import available
        if not available():
            self.skipTest("Stockfish binary unavailable")

    def test_three_distinct_legal_lines_from_start(self):
        r = _client().post("/api/analysis/lines", json={
            "fen": self.FEN_START, "lines": 3, "engine": "stockfish"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["engine"], "stockfish17")
        lines = data["lines"]
        self.assertEqual(len(lines), 3)
        firsts = [l["san"] for l in lines]
        self.assertEqual(len(set(firsts)), 3, f"Multi-PV lines must differ: {firsts}")
        b = chess.Board()
        for l in lines:
            self.assertIn(chess.Move.from_uci(l["uci"]), b.legal_moves)
            self.assertIsInstance(l["eval_cp"], int)
            self.assertGreater(l["depth"], 0)
            self.assertTrue(l["line_san"][0] == l["san"])

    def test_line_cap_and_shape(self):
        r = _client().post("/api/analysis/lines", json={
            "fen": self.FEN_START, "lines": 99, "engine": "stockfish"})
        self.assertEqual(r.status_code, 200)
        self.assertLessEqual(len(r.json()["lines"]), 5)

    def test_invalid_fen_400(self):
        r = _client().post("/api/analysis/lines", json={
            "fen": "not a fen", "engine": "stockfish"})
        self.assertEqual(r.status_code, 400)

    def test_middlegame_lines_are_moves_of_the_side_to_move(self):
        fen = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK1NR w KQkq - 4 4"
        r = _client().post("/api/analysis/lines", json={"fen": fen, "lines": 2, "engine": "stockfish"})
        self.assertEqual(r.status_code, 200)
        b = chess.Board(fen)
        for l in r.json()["lines"]:
            self.assertIn(chess.Move.from_uci(l["uci"]), b.legal_moves)


class MaiaLinesTest(unittest.TestCase):
    FEN_AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"

    def setUp(self):
        from app.engine.maia_bot import available
        if not available():
            self.skipTest("Maia ONNX unavailable")

    def test_top_human_lines_with_shares(self):
        r = _client().post("/api/analysis/lines", json={
            "fen": self.FEN_AFTER_E4, "lines": 4, "engine": "maia", "elo": 1500})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["engine"], "maia3")
        lines = data["lines"]
        self.assertEqual(len(lines), 4)
        shares = [l["share"] for l in lines]
        self.assertTrue(all(0 < s <= 1 for s in shares))
        self.assertAlmostEqual(sum(shares), 1.0, delta=0.02)
        # descending by share
        self.assertEqual(shares, sorted(shares, reverse=True))
        b = chess.Board(self.FEN_AFTER_E4)
        for l in lines:
            self.assertIn(chess.Move.from_uci(l["uci"]), b.legal_moves)
        # opening theory sanity: replies to 1.e4 must include the classics
        sans = {l["san"] for l in lines}
        self.assertTrue(sans & {"c5", "e5", "c6", "e6", "d5", "Nf6"},
                        f"expected theory replies, got {sans}")

    def test_bot_move_endpoint_untouched(self):
        r = _client().post("/api/bot/move", json={
            "fen": self.FEN_AFTER_E4, "personality": "fischer", "era": "world", "depth": 2})
        self.assertEqual(r.status_code, 200)
        self.assertIn("move", r.json())


if __name__ == "__main__":
    unittest.main()
