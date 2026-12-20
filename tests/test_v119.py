"""v1.19: Kasparov style-clone bot (real-game repertoire book), Carlsen book v2
(elite OTB corpus 2001-2026), Fischer photo avatar, and the Maia black-side
tokenizer regression.

The Maia regression guards a production bug: when the board was mirrored for the
black side, piece colors were NOT swapped (the condition was a no-op), so the
model received a position it never saw in training -> near-uniform logits ->
Maia-3 played near-random whenever it had Black.
"""
import unittest

import numpy as np
import chess

from app.engine.bot import BOT_PERSONALITIES
from app.engine.openings import (
    _load_carlsen_book,
    _load_kasparov_book,
    _load_tal_book,
    find_carlsen_continuation,
    find_kasparov_continuation,
    find_tal_continuation,
)
from app.engine.maia_bot import _move_index, _tokenize_board
from app.server import WEBSITE_ROSTER, get_or_create_bot


def _key(board: chess.Board) -> str:
    return " ".join(board.fen().split()[:4])


class KasparovBotTest(unittest.TestCase):
    """v1.19: Garry Kasparov — style clone + position-keyed repertoire book."""

    def test_in_roster_and_personalities(self):
        self.assertIn("kasparov", WEBSITE_ROSTER)
        self.assertIn("kasparov", BOT_PERSONALITIES)
        p = BOT_PERSONALITIES["kasparov"]
        self.assertEqual(p["avatar"], "\u2654")

    def test_book_loaded_from_real_games(self):
        book = _load_kasparov_book()
        self.assertGreater(len(book), 1000)  # 1,380 entries from 2,127 games
        start = _key(chess.Board())
        self.assertIn(start, book)
        # Career argmax first move: 1.d4 (532 games) ahead of 1.e4 (476)
        self.assertEqual(book[start]["move"], "d2d4")
        self.assertGreater(book[start]["alt"]["e2e4"], 400)

    def test_najdorf_as_black(self):
        # vs 1.e4 his argmax reply is the Sicilian (310 games)
        b = chess.Board()
        b.push_uci("e2e4")
        self.assertEqual(_load_kasparov_book()[_key(b)]["move"], "c7c5")

    def test_continuation_returns_legal_book_moves(self):
        for line in ([], ["e2e4"], ["d2d4"], ["e2e4", "c7c5", "g1f3"]):
            uci = find_kasparov_continuation(line)
            self.assertIsNotNone(uci, f"book miss on line {line}")
            b = chess.Board()
            for mv in line:
                b.push_uci(mv)
            self.assertIn(chess.Move.from_uci(uci), b.legal_moves)
            key = _key(b)
            self.assertIn(uci, _load_kasparov_book()[key]["alt"])

    def test_bot_uses_repertoire_book(self):
        bot = get_or_create_bot("kasparov")
        self.assertIsNotNone(bot)
        mv, info = bot.choose_move(chess.Board(), depth=2)
        self.assertIsNotNone(mv)
        start = _key(chess.Board())
        self.assertIn(mv.uci(), _load_kasparov_book()[start]["alt"])
        self.assertEqual(info.get("gambit_name"), "Kasparov Repertoire")


class CarlsenBookV2Test(unittest.TestCase):
    """v1.19: Carlsen book rebuilt from his real elite OTB games (2001-2026)."""

    def test_book_v2_shape(self):
        book = _load_carlsen_book()
        self.assertGreater(len(book), 2000)  # 2,466 entries from 7,816 games
        start = _key(chess.Board())
        self.assertIn(start, book)
        self.assertEqual(book[start]["move"], "e2e4")  # 1,732 vs d4 1,183
        self.assertGreater(book[start]["alt"]["e2e4"], 1500)

    def test_open_sicilian_as_white(self):
        b = chess.Board()
        for uci in ("e2e4", "c7c5"):
            b.push_uci(uci)
        self.assertEqual(_load_carlsen_book()[_key(b)]["move"], "g1f3")

    def test_continuation_legal(self):
        for line in ([], ["e2e4", "c7c5"], ["d2d4", "g8f6"]):
            uci = find_carlsen_continuation(line)
            self.assertIsNotNone(uci)
            b = chess.Board()
            for mv in line:
                b.push_uci(mv)
            self.assertIn(chess.Move.from_uci(uci), b.legal_moves)


class FischerAvatarTest(unittest.TestCase):
    """v1.19: photo avatar for Bobby Fischer served from /static/avatars/."""

    def test_fischer_has_avatar_url(self):
        p = BOT_PERSONALITIES["fischer"]
        self.assertEqual(p.get("avatar_url"), "/static/avatars/fischer.png")

    def test_avatar_file_served(self):
        from fastapi.testclient import TestClient
        from app.server import app

        client = TestClient(app)
        r = client.get("/static/avatars/fischer.png")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["content-type"].startswith("image/"), True)
        self.assertGreater(len(r.content), 10_000)


class PersonalityApiTest(unittest.TestCase):
    def test_api_lists_kasparov_and_avatar_urls(self):
        from fastapi.testclient import TestClient
        from app.server import app

        client = TestClient(app)
        r = client.get("/api/personalities")
        self.assertEqual(r.status_code, 200)
        ps = r.json()["personalities"]
        ids = [p["id"] for p in ps]
        self.assertIn("kasparov", ids)
        fisch = next(p for p in ps if p["id"] == "fischer")
        self.assertEqual(fisch.get("avatar_url"), "/static/avatars/fischer.png")
        kasp = next(p for p in ps if p["id"] == "kasparov")
        self.assertIsNone(kasp.get("avatar_url"))


class MaiaBlackSideRegressionTest(unittest.TestCase):
    """v1.19 regression: mirrored black-to-move boards must encode exactly like
    their color-swapped white-to-move twins (chess.Board.mirror semantics)."""

    def test_tokenizer_mirror_equivalence(self):
        for line in (["e2e4"], ["d2d4", "d7d5", "c2c4"], ["e2e4", "c7c5", "g1f3"]):
            b = chess.Board()
            for mv in line:
                b.push_uci(mv)
            self.assertTrue(b.turn == chess.BLACK)
            a = _tokenize_board(b)
            c = _tokenize_board(b.mirror())
            self.assertTrue(
                np.array_equal(a, c),
                f"black-side encoding mismatch after {line}: "
                f"{int(a.sum())} vs {int(c.sum())} tokens",
            )

    def test_black_side_opening_is_theory(self):
        from app.engine import maia_bot

        if not maia_bot.available():
            self.skipTest("onnxruntime / Maia model unavailable")
        b = chess.Board()
        b.push_uci("e2e4")
        logits, _ = maia_bot.predict(b, elo_self=2600, elo_oppo=2600)
        scored = []
        for mv in b.legal_moves:
            idx = _move_index(mv.uci(), black=True)
            if idx is not None:
                scored.append((float(logits[idx]), mv.uci()))
        scored.sort(reverse=True)
        spread = scored[0][0] - scored[4][0]
        self.assertGreater(
            spread, 0.95,
            f"black-side logits look like noise (top-1 vs top-5 spread {spread:.2f})",
        )
        self.assertIn(scored[0][1], {"e7e5", "c7c5", "d7d5"})


class KasparovUiTest(unittest.TestCase):
    """v1.19.1 regression: the JS RETIRED_BOTS filter silently hides any id it
    contains from the personality dropdown, offline fallback and bot card —
    kasparov was left there from its v1.16 retirement, so v1.19 shipped with
    the bot invisible in the UI even though the API served it."""

    def _html(self) -> str:
        import os
        path = os.path.join(os.path.dirname(__file__), "..", "app", "static", "index.html")
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_kasparov_not_in_retired_filter(self):
        # v1.20: tal removed from the filter too — neither legend may be listed here
        self.assertIn("window.RETIRED_BOTS = ['alien_gambit', 'rosen_trap', 'morphy'];",
                      self._html())

    def test_kasparov_option_present(self):
        html = self._html()
        self.assertIn('option value="kasparov"', html)
        self.assertIn('id: "kasparov"', html)  # offline fallback entry

    def test_tal_option_present(self):
        html = self._html()
        self.assertIn('option value="tal"', html)
        self.assertIn('id: "tal"', html)  # offline fallback entry


class TalBotTest(unittest.TestCase):
    """v1.20: Mikhail Tal — style clone + position-keyed repertoire book."""

    def test_in_roster_and_personalities(self):
        self.assertIn("tal", WEBSITE_ROSTER)
        self.assertIn("tal", BOT_PERSONALITIES)
        p = BOT_PERSONALITIES["tal"]
        self.assertEqual(p["avatar"], "\u265d")
        self.assertEqual(p["avatar_url"], "/static/avatars/tal.png")
        w = p["weights"]
        self.assertEqual(w.king_attack_weight, 38.0)
        self.assertEqual(w.gambit_aggression, 2.4)

    def test_book_loaded_from_real_games(self):
        book = _load_tal_book()
        self.assertGreater(len(book), 1500)  # 1,562 entries from 2,431 games
        start = _key(chess.Board())
        self.assertIn(start, book)
        # Career argmax first move: 1.e4 (753 games) ahead of Nf3 (168) / d4 (161)
        self.assertEqual(book[start]["move"], "e2e4")
        self.assertGreater(book[start]["alt"]["g1f3"], 100)

    def test_sicilian_as_black(self):
        # vs 1.e4 his argmax reply is the Sicilian (304 games)
        b = chess.Board()
        b.push_uci("e2e4")
        self.assertEqual(_load_tal_book()[_key(b)]["move"], "c7c5")

    def test_continuation_returns_legal_book_moves(self):
        for line in ([], ["e2e4"], ["d2d4"], ["e2e4", "c7c5", "g1f3", "d7d6"]):
            uci = find_tal_continuation(line)
            self.assertIsNotNone(uci, f"book miss on line {line}")
            b = chess.Board()
            for mv in line:
                b.push_uci(mv)
            self.assertIn(chess.Move.from_uci(uci), b.legal_moves)
            key = _key(b)
            self.assertIn(uci, _load_tal_book()[key]["alt"])

    def test_bot_uses_repertoire_book(self):
        bot = get_or_create_bot("tal")
        self.assertIsNotNone(bot)
        mv, info = bot.choose_move(chess.Board(), depth=2)
        self.assertIsNotNone(mv)
        start = _key(chess.Board())
        self.assertIn(mv.uci(), _load_tal_book()[start]["alt"])
        self.assertEqual(info.get("gambit_name"), "Tal Repertoire")

    def test_avatar_file_served(self):
        from fastapi.testclient import TestClient
        from app.server import app

        client = TestClient(app)
        r = client.get("/static/avatars/tal.png")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["content-type"].startswith("image/"), True)
        self.assertGreater(len(r.content), 10_000)


if __name__ == "__main__":
    unittest.main()
