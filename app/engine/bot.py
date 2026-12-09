"""
Chess Bot Implementation with Personality Presets & Gambit Book Integration.
"""
from typing import Optional, Tuple, Dict, Any, List
import chess
from .evaluator import Evaluator, EvalWeights
from .search import SearchEngine
from .openings import GAMBITS, find_gambit_continuation_with_name, get_gambit_by_id, find_carlsen_continuation

BOT_PERSONALITIES: Dict[str, Dict[str, Any]] = {
    "tal": {
        "id": "tal",
        "name": "Mikhail Tal (The Magician)",
        "avatar": "🧙‍♂️",
        "description": "Hyper-aggressive, sacrifices material for king attacks, open diagonals, and chaotic complications.",
        "preferred_gambits": ["kings_gambit", "danish_gambit", "halloween_gambit", "latvian_gambit"],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Mikhail Tal",
            pawn_val=90.0,            # Values pawns less, sacrifices them readily
            knight_val=330.0,
            bishop_val=345.0,
            rook_val=490.0,
            queen_val=920.0,
            mobility_weight=14.0,     # Huge value on open lines
            center_control_weight=18.0,
            king_attack_weight=38.0,  # Devastating king attack bonus
            development_weight=22.0,
            open_file_weight=20.0,
            bishop_pair_weight=50.0,
            gambit_aggression=2.4     # 240% tactical aggression
        )
    },
    "morphy": {
        "id": "morphy",
        "name": "Paul Morphy (The Romantic)",
        "avatar": "⚔️",
        "description": "Rapid development, open files, classical piece harmony, and relentless central tempo.",
        "preferred_gambits": ["evans_gambit", "kings_gambit", "scotch_gambit"],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Paul Morphy",
            pawn_val=95.0,
            knight_val=320.0,
            bishop_val=335.0,
            rook_val=510.0,
            queen_val=900.0,
            mobility_weight=11.0,
            center_control_weight=22.0,
            king_attack_weight=28.0,
            development_weight=32.0,  # Prioritizes getting all pieces active immediately
            open_file_weight=25.0,
            bishop_pair_weight=45.0,
            gambit_aggression=2.0
        )
    },
    "kasparov": {
        "id": "kasparov",
        "name": "Garry Kasparov (The Boss)",
        "avatar": "👑",
        "description": "Deep dynamic calculation, crushing central initiative, and suffocating pressure.",
        "preferred_gambits": ["queens_gambit", "evans_gambit", "smith_morra", "benko_gambit"],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Garry Kasparov",
            pawn_val=100.0,
            knight_val=325.0,
            bishop_val=335.0,
            rook_val=505.0,
            queen_val=915.0,
            mobility_weight=10.0,
            center_control_weight=24.0,
            king_attack_weight=26.0,
            development_weight=20.0,
            open_file_weight=18.0,
            bishop_pair_weight=42.0,
            gambit_aggression=1.7
        )
    },
    "rosen_trap": {
        "id": "rosen_trap",
        "name": "The Trap Master (Stafford Specialist)",
        "avatar": "🎯",
        "description": "Loves sneaky counter-gambits, poisoned pawns, and sudden checkmating ambushes.",
        "preferred_gambits": ["stafford_gambit", "englund_gambit", "budapest_gambit", "albin_countergambit"],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Trap Master",
            pawn_val=85.0,            # Happy to be 1 or 2 pawns down for a trap
            knight_val=330.0,
            bishop_val=340.0,
            rook_val=495.0,
            queen_val=930.0,
            mobility_weight=15.0,
            center_control_weight=16.0,
            king_attack_weight=35.0,
            development_weight=24.0,
            open_file_weight=18.0,
            bishop_pair_weight=45.0,
            gambit_aggression=2.2
        )
    },
    "alien_gambit": {
        "id": "alien_gambit",
        "name": "Alien Gambit (The Invader)",
        "avatar": "👽",
        "description": "Obsessed with brilliant knight sacrifices like the Alien Gambit Nxf7!! — hunts the enemy king with stunning, engine-approved sacrifices.",
        "preferred_gambits": ["alien_gambit", "halloween_gambit", "danish_gambit"],
        "default_depth": 4,
        "weights": EvalWeights(
            name="Alien Gambit",
            pawn_val=78.0,            # Material means nothing — brilliance means everything
            knight_val=330.0,
            bishop_val=340.0,
            rook_val=480.0,
            queen_val=940.0,
            mobility_weight=16.0,
            center_control_weight=18.0,
            king_attack_weight=44.0,  # Highest attack pressure of any style
            king_safety_weight=5.0,   # Ignores its own king's safety entirely
            development_weight=26.0,
            open_file_weight=20.0,
            bishop_pair_weight=40.0,
            gambit_aggression=3.0     # 300% tactical aggression — brilliant sacrifice machine
        )
    },
    "trained": {
        "id": "trained",
        "name": "Custom Trained AI Bot",
        "avatar": "🤖",
        "description": "Trained by reinforcement learning and master games to master aggressive gambit play.",
        "preferred_gambits": [],
        "default_depth": 4,
        "weights": EvalWeights(name="Trained Bot")
    },
    # Style clone built from Magnus Carlsen's real Lichess games (11,013 games).
    # Opening book: app/engine/carlsen_book.json (position-keyed, his real choices).
    # Weights from measured style: fast castling + survival (king_safety 26),
    # endgame grinding (passed_pawn 32, structure -16), low sac aggression (14/1.0),
    # clean development (20) — see analysis/carlsen_style.json.
    "carlsen": {
        "id": "carlsen",
        "name": "Magnus Carlsen (Style Clone)",
        "avatar": "🐐",
        "description": "Style clone from 11,013 real Lichess games: universal openings (1.e4/1.d4/1.c4/1.Nf3 + Modern setups), fast kingside castling, and relentless endgame grinding — wins even from worse positions.",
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
    }
}


class ChessBot:
    def __init__(self, personality_id: str = "tal", custom_weights: Optional[EvalWeights] = None):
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
        sf_elo: Optional[float] = None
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
