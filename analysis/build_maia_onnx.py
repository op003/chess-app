"""Build Maia v1 (CSSLab) LC0 .pb.gz weights -> pure ONNX graph (no TF needed).

Graph: input(1,112,8,8) -> conv+BN+relu -> 6x(SE-residual) -> policy head
(conv 3x3 64->64 +BN+relu -> conv 3x3 64->80+bias -> flatten -> lc0 policy map
Gemm -> softmax) and value head (conv 1x1 64->32 +BN+relu -> flatten -> dense
128 -> dense 3 WDL).

Weight source: CSSLab/maia-chess maia_weights/maia-<elo>.pb.gz (MIT license),
parsed by the repo's own Net parser. Policy map: repo's lc0_az_policy_map.
"""
import os, sys, time, gzip, argparse
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'
sys.path.insert(0, '/tmp/maia-repo/move_prediction')
import numpy as np
import chess
import onnx
from onnx import helper, TensorProto, numpy_helper

from maia_chess_backend.maia.net import Net
from maia_chess_backend.maia.lc0_az_policy_map import make_map
from maia_chess_backend.maia.policy_index import policy_index

PIECE_ORDER = [chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING]

def board_to_planes(board: chess.Board, rule50: int = 0) -> np.ndarray:
    """LC0 classical 112-plane input, side-to-move perspective (NCHW)."""
    planes = np.zeros((112, 8, 8), dtype=np.float32)
    mirror = board.turn == chess.BLACK
    own, opp = board.turn, not board.turn
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece is None:
            continue
        view = chess.square_mirror(sq) if mirror else sq
        pi = PIECE_ORDER.index(piece.piece_type) + (0 if piece.color == own else 6)
        pi = pi if pi < 6 else pi  # own first (0-5), opponent (6-11)
        planes[pi, chess.square_rank(view), chess.square_file(view)] = 1.0
    planes[12] = 0.0  # repetition (unused by maia v1 inference)
    us, them = board.turn, not board.turn
    planes[104] = bool(board.has_queenside_castling_rights(us))
    planes[105] = bool(board.has_kingside_castling_rights(us))
    planes[106] = bool(board.has_queenside_castling_rights(them))
    planes[107] = bool(board.has_kingside_castling_rights(them))
    planes[108] = 1.0 if board.turn == chess.BLACK else 0.0
    planes[109] = min(rule50, 99) / 99.0
    return planes

class OnnxBuilder:
    def __init__(self):
        self.nodes = []
        self.inits = []
        self.counter = 0

    def _name(self, tag):
        self.counter += 1
        return f"{tag}{self.counter}"

    def conv(self, x, w, b=None, strides=(1, 1)):
        n = self._name('conv')
        wname = n + '_w'
        self.inits.append(numpy_helper.from_array(w.astype(np.float32), wname))
        inputs = [x, wname]
        if b is not None:
            bname = n + '_b'
            self.inits.append(numpy_helper.from_array(b.astype(np.float32), bname))
            inputs.append(bname)
        self.nodes.append(helper.make_node('Conv', inputs, [n], strides=list(strides), pads=[1, 1, 1, 1]))
        return n

    def conv1x1(self, x, w, b=None):
        n = self._name('conv1')
        wname = n + '_w'
        self.inits.append(numpy_helper.from_array(w.astype(np.float32), wname))
        inputs = [x, wname]
        if b is not None:
            bname = n + '_b'
            self.inits.append(numpy_helper.from_array(b.astype(np.float32), bname))
            inputs.append(bname)
        self.nodes.append(helper.make_node('Conv', inputs, [n]))
        return n

    def bn(self, x, gamma, beta, mean, std):
        n = self._name('bn')
        scale = gamma.astype(np.float32)
        b = beta.astype(np.float32)
        m = mean.astype(np.float32)
        v = (std.astype(np.float32) ** 2)
        self.inits += [
            numpy_helper.from_array(scale, n + '_s'),
            numpy_helper.from_array(b, n + '_b'),
            numpy_helper.from_array(m, n + '_m'),
            numpy_helper.from_array(v, n + '_v'),
        ]
        out = n + '_o'
        self.nodes.append(helper.make_node('BatchNormalization', [x, n + '_s', n + '_b', n + '_m', n + '_v'], [out], epsilon=1e-5))
        return out

    def relu(self, x):
        n = self._name('relu')
        self.nodes.append(helper.make_node('Relu', [x], [n]))
        return n

    def gemm(self, x, w, b=None, transB=True):
        n = self._name('gemm')
        wname = n + '_w'
        self.inits.append(numpy_helper.from_array(w.astype(np.float32), wname))
        inputs = [x, wname]
        if b is not None:
            bname = n + '_b'
            self.inits.append(numpy_helper.from_array(b.astype(np.float32), bname))
            inputs.append(bname)
        self.nodes.append(helper.make_node('Gemm', inputs, [n], transA=0, transB=1 if transB else 0))
        return n

    def add(self, a, b):
        n = self._name('add')
        self.nodes.append(helper.make_node('Add', [a, b], [n]))
        return n

    def mul(self, a, b):
        n = self._name('mul')
        self.nodes.append(helper.make_node('Mul', [a, b], [n]))
        return n

    def se_block(self, x, w1, b1, w2, b2, channels=64, squeeze=8):
        pooled = self._name('gap')
        self.nodes.append(helper.make_node('GlobalAveragePool', [x], [pooled]))
        flat = self._name('flat')
        self.nodes.append(helper.make_node('Flatten', [pooled], [flat], axis=1))
        h = self.gemm(flat, w1.reshape(squeeze, channels), b1)   # lc0 (out=8,in=64), transB=1
        h = self.relu(h)
        exc = self.gemm(h, w2.reshape(2 * channels, squeeze), b2)  # lc0 (out=128,in=8), transB=1
        gam = self._name('gam_r'); bet = self._name('bet_r')
        self.nodes.append(helper.make_node('Split', [exc], [gam, bet], axis=1))
        gamr = self._name('gam_sh')
        self.nodes.append(helper.make_node('Reshape', [gam, self._shape([1, channels, 1, 1])], [gamr]))
        betr = self._name('bet_sh')
        self.nodes.append(helper.make_node('Reshape', [bet, self._shape([1, channels, 1, 1])], [betr]))
        sig = self._name('sig')
        self.nodes.append(helper.make_node('Sigmoid', [gamr], [sig]))
        scaled = self.mul(x, sig)
        biased = self.add(scaled, betr)
        return biased

    def _shape(self, dims):
        name = self._name('shape')
        self.inits.append(numpy_helper.from_array(np.array(dims, dtype=np.int64), name))
        return name

    def res_block(self, x, w1, bn1, w2, bn2, se):
        h = self.relu(self.bn(self.conv(x, w1), *bn1))
        h = self.bn(self.conv(h, w2), *bn2)
        h = self.se_block(h, *se)
        return self.relu(self.add(x, h))

def build_model(pb_path, out_path):
    net = Net()
    net.parse_proto(pb_path)
    w = net.get_weights()
    assert len(w) == 105, f'unexpected weight count {len(w)}'
    b = OnnxBuilder()

    # input conv + BN + relu
    x = b.conv('X', w[0].reshape(64, 112, 3, 3))
    x = b.relu(b.bn(x, w[1], w[2], w[3], w[4]))

    # 6 residual blocks
    for i in range(6):
        base = 5 + 14 * i
        x = b.res_block(x, w[base].reshape(64, 64, 3, 3),
                        (w[base+1], w[base+2], w[base+3], w[base+4]),
                        w[base+5].reshape(64, 64, 3, 3),
                        (w[base+6], w[base+7], w[base+8], w[base+9]),
                        (w[base+10], w[base+11], w[base+12], w[base+13]))

    # policy head: conv 3x3 64->64 +BN+relu, conv 3x3 64->80 + bias, flatten, map, softmax
    p = b.relu(b.bn(b.conv(x, w[89].reshape(64, 64, 3, 3)), w[90], w[91], w[92], w[93]))
    p = b.conv(p, w[94].reshape(80, 64, 3, 3), w[95])
    pflat = b._name('pflat')
    b.nodes.append(helper.make_node('Flatten', [p], [pflat], axis=1))
    cmap = make_map('matrix')              # (5120, 1858)
    logits = b.gemm(pflat, cmap, transB=False)   # (1,5120) x (5120,1858)
    pol = b._name('policy')
    b.nodes.append(helper.make_node('Softmax', [logits], [pol], axis=-1))

    # value head: conv 1x1 64->32 +BN+relu -> dense 128 -> dense 3 (wdl logits)
    v = b.relu(b.bn(b.conv1x1(x, w[96].reshape(32, 64, 1, 1)), w[97], w[98], w[99], w[100]))
    vflat = b._name('vflat')
    b.nodes.append(helper.make_node('Flatten', [v], [vflat], axis=1))
    vd = b.relu(b.gemm(vflat, w[101].reshape(128, 2048), w[102]))
    vout = b.gemm(vd, w[103].reshape(3, 128), w[104])

    inp = helper.make_tensor_value_info('X', TensorProto.FLOAT, [1, 112, 8, 8])
    graph = helper.make_graph(b.nodes, 'maia', [inp],
        [helper.make_tensor_value_info(pol, TensorProto.FLOAT, [1, 1858]),
         helper.make_tensor_value_info(vout, TensorProto.FLOAT, [1, 3])],
        b.inits)
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 17)])
    model.ir_version = 8
    onnx.checker.check_model(model)
    onnx.save(model, out_path)
    print('saved', out_path, os.path.getsize(out_path) // 1024, 'KB')

def run_session(path):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return ort.InferenceSession(path, so, providers=['CPUExecutionProvider'])

def predict(sess, board, rule50=0):
    x = board_to_planes(board, rule50)[None]
    pol, val = sess.run(None, {'X': x})
    return pol[0], val[0]

def validate(path):
    sess = run_session(path)
    t0 = time.time()
    b = chess.Board()
    pol, val = predict(sess, b)
    top = sorted(range(1858), key=lambda i: -pol[i])[:6]
    print('startpos top6:', [(policy_index[i], round(float(pol[i]), 4)) for i in top])
    print('startpos wdl:', np.round(val, 3))

    b2 = chess.Board('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1')
    pol2, _ = predict(sess, b2)
    t2 = sorted(range(1858), key=lambda i: -pol2[i])[:3]
    print('mate-in-1 (expect d1d8):', [(policy_index[i], round(float(pol2[i]), 4)) for i in t2])

    b3 = chess.Board(); b3.push_uci('e2e4')
    pol3, _ = predict(sess, b3)
    t3 = sorted(range(1858), key=lambda i: -pol3[i])[:5]
    print('after 1.e4 black:', [(policy_index[i], round(float(pol3[i]), 4)) for i in t3])

    # latency (batch=1)
    xs = np.stack([board_to_planes(chess.Board()) for _ in range(50)])
    t0 = time.time()
    for i in range(50):
        sess.run(None, {'X': xs[i:i+1]})
    print(f'latency: {(time.time()-t0)/50*1000:.1f} ms/move (CPU)')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--pb', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--validate', action='store_true')
    a = ap.parse_args()
    build_model(a.pb, a.out)
    if a.validate:
        validate(a.out)
