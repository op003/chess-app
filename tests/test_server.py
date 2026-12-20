"""
Unit tests for the Chess Server endpoint functions directly.
"""
import sys
import os
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import HTTPException

from app.server import (
    get_all_gambits,
    get_personalities,
    request_bot_move,
    evaluate_position,
    get_trained_weights,
    review_game,
    require_admin,
    MoveRequest,
    EvalRequest,
    ReviewRequest
)


class TestServerAPI(unittest.TestCase):
    def test_get_gambits(self):
        res = get_all_gambits()
        self.assertIn("gambits", res)
        self.assertGreater(len(res["gambits"]), 5)

    def test_get_personalities(self):
        res = get_personalities()
        self.assertIn("personalities", res)
        p_ids = [p["id"] for p in res["personalities"]]
        # v1.20: roster = the final four + Fischer + Kasparov + Tal
        self.assertIn("trained", p_ids)
        self.assertIn("carlsen", p_ids)
        self.assertIn("maia3", p_ids)
        self.assertIn("stockfish", p_ids)
        self.assertIn("fischer", p_ids)
        self.assertIn("kasparov", p_ids)
        self.assertIn("tal", p_ids)
        self.assertNotIn("morphy", p_ids)
        self.assertEqual(len(p_ids), 7)

    def test_bot_move(self):
        req = MoveRequest(
            fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            personality="trained",
            depth=2
        )
        res = request_bot_move(req)
        self.assertIn("move", res)
        self.assertIn("san", res)
        self.assertIn("fen_after", res)
        self.assertIn("comment", res)

    def test_evaluate_position(self):
        req = EvalRequest(
            fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
            personality="tal"
        )
        res = evaluate_position(req)
        self.assertIn("eval_cp", res)
        self.assertIn("eval_pawns", res)
        self.assertIn("turn", res)
        self.assertEqual(res["turn"], "black")

    def test_trained_weights(self):
        res = get_trained_weights()
        self.assertIn("mobility_weight", res)

    def test_review_game_endpoint(self):
        import asyncio
        req = ReviewRequest(moves=["e2e4", "e7e5", "g1f3", "b8c6"], depth=2)
        res = asyncio.run(review_game(req))
        self.assertIn("summary", res)
        self.assertIn("moves", res)
        self.assertIn("eval_history", res)
        self.assertEqual(len(res["moves"]), 4)


if __name__ == "__main__":
    unittest.main()


class TestAdminGate(unittest.TestCase):
    """v1.18: mutation endpoints are gated when ADMIN_TOKEN is configured."""

    def _request(self, header=None, query=""):
        from starlette.requests import Request
        headers = []
        if header:
            headers = [(b"x-admin-token", header.encode())]
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/train/start",
            "headers": headers,
            "query_string": query.encode(),
        }
        return Request(scope)

    def test_open_when_token_unset(self):
        import app.server as server
        old = server.ADMIN_TOKEN
        server.ADMIN_TOKEN = None
        try:
            self.assertIsNone(require_admin(self._request()))
        finally:
            server.ADMIN_TOKEN = old

    def test_missing_token_rejected(self):
        import app.server as server
        old = server.ADMIN_TOKEN
        server.ADMIN_TOKEN = "s3cret"
        try:
            with self.assertRaises(HTTPException) as ctx:
                require_admin(self._request())
            self.assertEqual(ctx.exception.status_code, 403)
        finally:
            server.ADMIN_TOKEN = old

    def test_wrong_token_rejected_and_right_token_accepted(self):
        import app.server as server
        old = server.ADMIN_TOKEN
        server.ADMIN_TOKEN = "s3cret"
        try:
            with self.assertRaises(HTTPException):
                require_admin(self._request(header="nope"))
            self.assertIsNone(require_admin(self._request(header="s3cret")))
            self.assertIsNone(require_admin(self._request(query="admin_token=s3cret")))
        finally:
            server.ADMIN_TOKEN = old
