"""
Chess Bot Implementation with Personality Presets & Gambit Book Integration.
"""
from typing import Optional, Tuple, Dict, Any, List
import chess
from .evaluator import Evaluator, EvalWeights
from .search import SearchEngine
from .openings import GAMBITS, find_gambit_continuation_with_name, get_gambit_by_id, find_carlsen_continuation, find_kasparov_continuation, find_tal_continuation

BOT_PERSONALITIES: Dict[str, Dict[str, Any]] = {
    "trained": {
        "id": "trained",
        "name": "Custom Trained AI Bot",
        "avatar": "🤖",
        "description": "Trained by reinforcement learning and master games to master aggressive gambit play.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(name="Trained Bot")
    },
    # Style clone built from Magnus Carlsen's real elite OTB games (7,816 standard
    # games, 2001-2026: WCh cycles, Candidates, super-tournaments).
    # Opening book: app/engine/carlsen_book.json (position-keyed, his real choices).
    # Weights from measured style: fast castling + survival (king_safety 26),
    # endgame grinding (passed_pawn 32, structure -16), low sac aggression (14/1.0),
    # clean development (20) — see analysis/carlsen_style.json.
    "carlsen": {
        "id": "carlsen",
        "name": "Magnus Carlsen (Style Clone)",
        "avatar": "🐐",
        "description": "Style clone from 7,816 real elite OTB games (2001-2026: WCh cycles, Candidates, super-tournaments): 1.e4/1.d4/1.c4/1.Nf3, open Sicilians and Rossolimo as White, both e5/c5 as Black, and relentless endgame grinding — wins even from worse positions.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Carlsen Style Clone",
            pawn_val=100.0,
            knight_val=320.0,
            bishop_val=330.0,
            rook_val=500.0,
            queen_val=900.0,
            pst_weight=1.0,
            mobility_weight=10.0,
            center_control_weight=18.0,
            king_attack_weight=14.0,
            king_safety_weight=26.0,
            development_weight=20.0,
            open_file_weight=16.0,
            bishop_pair_weight=40.0,
            passed_pawn_weight=32.0,
            pawn_structure_weight=-16.0,
            gambit_aggression=1.0
        )
    },
    # v1.19: Garry Kasparov — style clone from his real OTB games (2,127 standard
    # games, 1976-2021, user-supplied corpus). Position-keyed opening book
    # (app/engine/kasparov_book.json): d4/e4 attacks as White, Najdorf Sicilian
    # and Nf6/KID structures as Black. Runs on the Gen-6 trained weights
    # (weights/trained_kasparov.json) — the most aggressive profile in the roster.
    "kasparov": {
        "id": "kasparov",
        "name": "Garry Kasparov (Style Clone)",
        "avatar": "\u2654",
        "description": "Style clone from 2,127 real OTB games (1976-2021): 1.d4/1.e4 attacks as White, the Najdorf Sicilian as Black, and the most aggressive Gen-6 weights in the roster (king_attack 29.3, gambit_aggression 1.7).",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Garry Kasparov",
            pawn_val=111.4,
            knight_val=360.0,
            bishop_val=370.0,
            rook_val=505.0,
            queen_val=915.0,
            pst_weight=1.0,
            mobility_weight=9.6,
            center_control_weight=20.9,
            king_attack_weight=29.3,
            king_safety_weight=15.5,
            development_weight=17.1,
            open_file_weight=15.2,
            bishop_pair_weight=47.9,
            passed_pawn_weight=24.9,
            pawn_structure_weight=-10.4,
            gambit_aggression=1.7
        )
    },
    # v1.11: Stockfish 17 — the real UCI engine as a separate GPL process.
    # Strength-dialable UCI_Elo 1320-2850; calibrated vs our champion (~SF 1500).
    "stockfish": {
        "id": "stockfish",
        "name": "Stockfish 17 (Engine)",
        "avatar": "\u265e",
        "description": "The world's strongest open-source engine (GPL, separate UCI process). Elo-dial 1320-2850 — push past the Champion toward chess.com bot levels.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Stockfish 17",
            pawn_val=100.0,
            knight_val=320.0,
            bishop_val=330.0,
            rook_val=500.0,
            queen_val=900.0,
            pst_weight=1.0,
            mobility_weight=10.0,
            center_control_weight=18.0,
            king_attack_weight=14.0,
            king_safety_weight=26.0,
            development_weight=20.0,
            open_file_weight=16.0,
            bishop_pair_weight=40.0,
            passed_pawn_weight=32.0,
            pawn_structure_weight=-16.0,
            gambit_aggression=1.0
        )
    },
    # v1.10: Maia-3 — human-like neural net trained on millions of human games.
    # Elo-conditioned (500-2600): plays like a typical human of the chosen level.
    # Served through the ONNX runtime, NOT the alpha-beta evaluator (no book).
    "maia3": {
        "id": "maia3",
        "name": "Maia-3 (Human-like AI)",
        "avatar": "\U0001f9e0",
        "description": "Neural network trained on millions of real human games. Elo-conditioned 500-2600 — dial it to your chess.com level for a realistic human sparring partner.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Maia-3 Human-like",
            pawn_val=100.0,
            knight_val=320.0,
            bishop_val=330.0,
            rook_val=500.0,
            queen_val=900.0,
            pst_weight=1.0,
            mobility_weight=10.0,
            center_control_weight=18.0,
            king_attack_weight=14.0,
            king_safety_weight=26.0,
            development_weight=20.0,
            open_file_weight=16.0,
            bishop_pair_weight=40.0,
            passed_pawn_weight=32.0,
            pawn_structure_weight=-16.0,
            gambit_aggression=1.0
        )
    },
    "fischer": {
        "id": "fischer",
        "name": "Bobby Fischer (All-Time Great)",
        "avatar": "\u265e",
        "avatar_url": "/static/avatars/fischer.png",
        "description": "Vendored FischerBot (MIT): openings from 731 of his real games with citations to the exact game, then its own engine, then a style model trained on his decisions that never overrides tactics. Era dial: age 13 (1956) to World Champion (1972).",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Bobby Fischer",
            pawn_val=100.0,
            knight_val=320.0,
            bishop_val=330.0,
            rook_val=500.0,
            queen_val=900.0,
            pst_weight=1.0,
            mobility_weight=10.0,
            center_control_weight=18.0,
            king_attack_weight=14.0,
            king_safety_weight=26.0,
            development_weight=20.0,
            open_file_weight=16.0,
            bishop_pair_weight=40.0,
            passed_pawn_weight=32.0,
            pawn_structure_weight=-16.0,
            gambit_aggression=1.0
        )
    },
    # v1.20: Mikhail Tal — style clone from his real OTB games (2,431 standard
    # games, 1952-1992, user-supplied corpus). Position-keyed opening book
    # (app/engine/tal_book.json): 1.e4 and classical open Sicilians, Sicilian
    # as Black. Preset weights from the pre-trained Tal profile: the most
    # fearless evaluation in the roster (king_attack 38, gambit_aggression 2.4,
    # king_safety 14) — the Magician from Riga.
    "tal": {
        "id": "tal",
        "name": "Mikhail Tal (Style Clone)",
        "avatar": "\u265d",
        "avatar_url": "/static/avatars/tal.png",
        "description": "Style clone from 2,431 real OTB games (1952-1992): 1.e4 and classical open Sicilians as White, the Sicilian as Black, and the most fearless weights in the roster (king_attack 38, gambit_aggression 2.4) — the Magician from Riga.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Mikhail Tal",
            pawn_val=90.0,
            knight_val=330.0,
            bishop_val=345.0,
            rook_val=490.0,
            queen_val=920.0,
            pst_weight=1.0,
            mobility_weight=14.0,
            center_control_weight=18.0,
            king_attack_weight=38.0,
            king_safety_weight=14.0,
            development_weight=22.0,
            open_file_weight=20.0,
            bishop_pair_weight=50.0,
            passed_pawn_weight=25.0,
            pawn_structure_weight=-12.0,
            gambit_aggression=2.4
        )
    }
}


class ChessBot:
    def __init__(self, personality_id: str = "trained", custom_weights: Optional[EvalWeights] = None):
        self.personality_id = personality_id
        personality = BOT_PERSONALITIES.get(personality_id) or next(iter(BOT_PERSONALITIES.values()))
        self.personality = personality
        self.name = personality["name"]
        self.avatar = personality["avatar"]

        weights = custom_weights or personality["weights"]
        self.evaluator = Evaluator(weights)
        self.search_engine = SearchEngine(self.evaluator)
        self.preferred_gambit_id: Optional[str] = None
        if personality.get("preferred_gambits"):
            self.preferred_gambit_id = personality["preferred_gambits"][0]

    def set_personality(self, personality_id: str, custom_weights: Optional[EvalWeights] = None):
        if personality_id in BOT_PERSONALITIES:
            self.personality_id = personality_id
            self.personality = BOT_PERSONALITIES[personality_id]
            self.name = self.personality["name"]
            self.avatar = self.personality["avatar"]
            weights = custom_weights or self.personality["weights"]
            self.evaluator.update_weights(weights)
            if self.personality.get("preferred_gambits"):
                self.preferred_gambit_id = self.personality["preferred_gambits"][0]

    def set_preferred_gambit(self, gambit_id: Optional[str]):
        self.preferred_gambit_id = gambit_id

    def update_weights(self, weights: EvalWeights):
        self.evaluator.update_weights(weights)

    @staticmethod
    def _history_matches_board(move_history_uci: List[str], board: chess.Board) -> bool:
        """True if replaying the UCI history from the start position reproduces `board`."""
        try:
            replay = chess.Board()
            for uci in move_history_uci:
                replay.push_uci(uci)
        except Exception:
            return False
        return replay.epd() == board.epd()

    def choose_move(
        self,
        board: chess.Board,
        depth: int = 4,
        max_time: float = 1.0,
        move_history: Optional[List[str]] = None,
        maia_elo: Optional[float] = None,
        sf_elo: Optional[float] = None,
        fischer_era: Optional[str] = None
    ) -> Tuple[Optional[chess.Move], Dict[str, Any]]:
        """
        Chooses the best move for the bot:
        1. Checks opening book for gambit continuations
        2. Falls back to Alpha-Beta search with personality evaluator
        """
        # Collect move history in UCI (prefer explicit history when board was constructed from FEN)
        if move_history is not None:
            move_history_uci = list(move_history)
        else:
            move_history_uci = [m.uci() for m in board.move_stack]

        # 1. Opening book check (only if the move history really leads to this position;
        #    otherwise e.g. an empty history on a mid-game FEN would "match" the first book move)
        # v1.10/v1.11: maia3 & stockfish route to their own engines — no gambit
        # book (the NN has its own human style; SF computes everything). They
        # fall back to the normal search when their engine is unavailable.
        if self.personality_id == "maia3" and maia_elo is not None:
            from .maia_bot import available as maia_available, choose_maia_move
            if maia_available():
                maia_move, maia_info = choose_maia_move(board, elo=maia_elo)
                if maia_move is not None:
                    return maia_move, maia_info
        if self.personality_id == "fischer" and fischer_era is not None:
            from .fischer_bot import fischer_available, choose_fischer_move
            if fischer_available():
                fischer_move, fischer_info = choose_fischer_move(board, era=fischer_era)
                if fischer_move is not None:
                    return fischer_move, fischer_info
        if self.personality_id == "stockfish" and sf_elo is not None:
            from .sf_bot import available as sf_available, choose_sf_move
            if sf_available():
                sf_move, sf_info = choose_sf_move(board, elo=sf_elo, depth=depth)
                if sf_move is not None:
                    return sf_move, sf_info
        book_move_uci, matched_gambit_name = (None, None)

        if self._history_matches_board(move_history_uci, board):
            if self.personality_id == "carlsen":
                # Position-keyed repertoire book built from Carlsen's real games
                carlsen_uci = find_carlsen_continuation(move_history_uci)
                if carlsen_uci:
                    book_move_uci, matched_gambit_name = carlsen_uci, "Carlsen Repertoire"
            elif self.personality_id == "kasparov":
                # v1.19: Position-keyed repertoire book built from Kasparov's real games
                kasparov_uci = find_kasparov_continuation(move_history_uci)
                if kasparov_uci:
                    book_move_uci, matched_gambit_name = kasparov_uci, "Kasparov Repertoire"
            elif self.personality_id == "tal":
                # v1.20: Position-keyed repertoire book built from Tal's real games
                tal_uci = find_tal_continuation(move_history_uci)
                if tal_uci:
                    book_move_uci, matched_gambit_name = tal_uci, "Tal Repertoire"
            if not book_move_uci:
                book_move_uci, matched_gambit_name = find_gambit_continuation_with_name(
                    move_history_uci, self.preferred_gambit_id
                )
        if book_move_uci:
            try:
                book_move = chess.Move.from_uci(book_move_uci)
                if book_move in board.legal_moves:
                    # Found valid book move; report the gambit the move actually came from
                    gambit_name = matched_gambit_name or "Book Gambit"
                    white_eval = self.evaluator.evaluate(board)
                    side_eval = white_eval if board.turn == chess.WHITE else -white_eval
                    return book_move, {
                        "is_book": True,
                        "gambit_name": gambit_name,
                        "comment": f"Playing {gambit_name} book line!",
                        "eval_cp": side_eval,
                        "nodes": 1,
                        "depth": 0,
                        "time": 0.001
                    }
            except Exception:
                pass

        # 2. Search Engine Calculation
        # v1.15.3: give the search the real game stack — the API passes a
        # stackless board (FEN only), so repetition awareness (threefold probe +
        # path-repetition rule) never saw played positions before. When the UCI
        # history reproduces exactly this position, search the replayed board
        # (with the full stack) instead.
        search_board = board
        if move_history_uci and self._history_matches_board(move_history_uci, board):
            try:
                replayed = chess.Board()
                for uci in move_history_uci:
                    replayed.push_uci(uci)
                search_board = replayed
            except Exception:
                search_board = board
        best_move, score, stats = self.search_engine.find_best_move(search_board, depth=depth, max_time=max_time)
        stats["is_book"] = False
        stats["eval_cp"] = score
        return best_move, stats
