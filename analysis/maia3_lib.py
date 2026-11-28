import numpy as np, chess, onnxruntime as ort
PN = {chess.PAWN:1, chess.KNIGHT:2, chess.BISHOP:3, chess.ROOK:4, chess.QUEEN:5, chess.KING:6}
def tokenize(board):
    t = np.zeros(64*12, dtype=np.float32)
    flip = board.turn == chess.BLACK
    for sq in chess.SQUARES:
        p = board.piece_at(sq)
        if p is None: continue
        idx = (sq ^ 56) if flip else sq
        colsw = (p.color != chess.WHITE) if flip else (p.color == chess.BLACK)
        t[idx*12 + PN[p.piece_type] - 1 + (6 if colsw else 0)] = 1.0
    return t
def move_index(uci, black):
    if len(uci) == 5:
        pc = {'q':0,'r':1,'b':2,'n':3}.get(uci[4])
        if pc is None: return None
        if black:
            if uci[1]!='2' or uci[3]!='1': return None
        else:
            if uci[1]!='7' or uci[3]!='8': return None
        return 4096 + (ord(uci[0])-97)*32 + (ord(uci[2])-97)*4 + pc
    if len(uci) != 4: return None
    fr = (int(uci[1])-1)*8 + (ord(uci[0])-97)
    to = (int(uci[3])-1)*8 + (ord(uci[2])-97)
    if black: fr ^= 56; to ^= 56
    return fr*64 + to
def make_session(path, threads=2):
    so = ort.SessionOptions()
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    so.intra_op_num_threads = threads
    return ort.InferenceSession(path, so, providers=['CPUExecutionProvider'])
def predict(sess, board, elo_self=1500.0, elo_oppo=1500.0):
    tokens = tokenize(board).reshape(1,64,12)
    lm, lv = sess.run(None, {'tokens': tokens,
        'elo_self': np.array([float(elo_self)], np.float32),
        'elo_oppo': np.array([float(elo_oppo)], np.float32)})
    black = board.turn == chess.BLACK
    scored = []
    for mv in board.legal_moves:
        idx = move_index(mv.uci(), black)
        if idx is not None: scored.append((float(lm[0][idx]), mv))
    scored.sort(key=lambda t: -t[0])
    v = lv[0]; wdl = np.exp(v - v.max()); wdl /= wdl.sum()
    return scored, wdl
