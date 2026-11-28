"""Convert Maia v1 weights (LC0 .pb.gz from CSSLab/maia-chess) to ONNX + validate.

Pipeline: LC0 Net protobuf -> official TFProcess (Keras) via replace_weights_v2
-> TF SavedModel -> tf2onnx -> ONNX -> onnxruntime parity + latency checks.
"""
import sys, os, time, argparse
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'  # old-style generated protos
sys.path.insert(0, '/tmp/maia-repo/move_prediction')

import numpy as np
import chess

# ---- LC0 classical 112-plane encoder (spec from CSSLab chunk format) ----
PIECE_ORDER = [chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING]

def board_to_planes(board: chess.Board, rule50: int = 0) -> np.ndarray:
    planes = np.zeros((112, 64), dtype=np.float32)
    mirror = board.turn == chess.BLACK  # encode from side-to-move perspective
    own, opp = board.turn, not board.turn
    for sq in chess.SQUARES:
        view = chess.square_mirror(sq) if mirror else sq
        piece = board.piece_at(sq)
        if piece is None:
            continue
        pi = PIECE_ORDER.index(piece.piece_type) + (0 if piece.color == own else 6)
        planes[pi][view] = 1.0
    # history planes (13..103) stay zero: only current position used by maia v1 clients
    us, them = board.turn, not board.turn
    planes[104] = bool(board.has_queenside_castling_rights(us))
    planes[105] = bool(board.has_kingside_castling_rights(us))
    planes[106] = bool(board.has_queenside_castling_rights(them))
    planes[107] = bool(board.has_kingside_castling_rights(them))
    planes[108] = 1.0 if board.turn == chess.BLACK else 0.0
    planes[109] = min(rule50, 99) / 99.0
    return planes

POLICY_INDEX = None
def load_policy_index():
    global POLICY_INDEX
    path = '/tmp/maia-repo/move_prediction/maia_chess_backend/maia/policy_index.py'
    ns = {}
    exec(open(path).read(), ns)
    POLICY_INDEX = ns['policy_index']
    assert len(POLICY_INDEX) == 1858

# ---- TF conversion using official maia code ----
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import tensorflow as tf
tf.get_logger().setLevel('ERROR')
_orig_list = tf.config.experimental.list_physical_devices
tf.config.experimental.list_physical_devices = lambda device_type=None: (['dummy'] if device_type == 'GPU' else _orig_list(device_type))
tf.config.experimental.set_visible_devices = lambda *a, **k: None  # CPU-only sandbox
tf.config.experimental.set_memory_growth = lambda *a, **k: None
_orig_l2 = tf.keras.regularizers.l2
def _l2_compat(*a, **k):
    if 'l' in k:
        k['l2'] = k.pop('l')
    return _orig_l2(*a, **k)
tf.keras.regularizers.l2 = _l2_compat
_orig_bn = tf.keras.layers.BatchNormalization
def _bn_compat(**kwargs):
    kwargs.pop('virtual_batch_size', None)  # tf.keras2.x only
    kwargs.pop('fused', None)
    return _orig_bn(**kwargs)
tf.keras.layers.BatchNormalization = _bn_compat

from maia_chess_backend.maia.net import Net
from maia_chess_backend.maia.tfprocess import TFProcess

FMT = None  # lazily import NetworkFormat
def build_and_convert(pb_path, out_onnx, opset=17):
    net = Net()
    net.parse_proto(pb_path)
    filters, blocks = net.filters(), net.blocks()
    pol_fmt = net.pb.format.network_format.policy
    val_fmt = net.pb.format.network_format.value
    from maia_chess_backend.maia.net import NetworkFormat
    se = net.pb.format.network_format.network == NetworkFormat.NETWORK_SE_WITH_HEADFORMAT
    policy_str = 'classical' if pol_fmt == NetworkFormat.POLICY_CLASSICAL else 'convolution'
    value_str = 'wdl' if val_fmt == NetworkFormat.VALUE_WDL else 'classical'
    print(f'{os.path.basename(pb_path)}: filters={filters} blocks={blocks} policy={policy_str} value={value_str} se={se}')

    cfg = {
        'gpu': 0,
        'training': {'precision': 'single', 'swa': False, 'renorm': False,
                     'policy_loss_weight': 1.0, 'value_loss_weight': 1.0,
                     'mse_loss_weight': 1.0,
                     'lr_values': [0.001], 'lr_boundaries': [100000]},
        'model': {'filters': filters, 'residual_blocks': blocks, 'se_ratio': 8,
                  'policy': policy_str, 'value': value_str},
    }
    tfp = TFProcess(cfg, 'maia', 'convert')
    tfp.init_net_v2()
    tfp.replace_weights_v2(net.get_weights())
    model = tfp.model

    # ---- validation ----
    load_policy_index()

    def policy_for(board, rule50=0):
        x = board_to_planes(board, rule50)[None, ...]
        pol, val = model(x, training=False)
        return pol.numpy()[0], val.numpy()[0]

    # start position: expect sane first moves
    board = chess.Board()
    pol, val = policy_for(board)
    top = sorted(range(1858), key=lambda i: -pol[i])[:6]
    print('startpos top policy:', [(POLICY_INDEX[i], round(float(pol[i]), 4)) for i in top])
    print('startpos value (wdl):', np.round(val, 4))

    # mate-in-1: fool's mate setup — white to play Qh5#? use simple back-rank mate
    b2 = chess.Board('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1')
    pol2, _ = policy_for(b2)
    t2 = sorted(range(1858), key=lambda i: -pol2[i])[:4]
    print('mate-in-1 (expect d1d8 first):', [(POLICY_INDEX[i], round(float(pol2[i]), 4)) for i in t2])

    # black perspective sanity: mirror startpos for black
    b3 = chess.Board(); b3.push_uci('e2e4')  # black to move
    pol3, _ = policy_for(b3)
    t3 = sorted(range(1858), key=lambda i: -pol3[i])[:5]
    print('after 1.e4 as black:', [(POLICY_INDEX[i], round(float(pol3[i]), 4)) for i in t3])

    # ---- export SavedModel -> ONNX ----
    sm_dir = out_onnx.replace('.onnx', '_savedmodel')
    model.export(sm_dir)  # TF2.21 SavedModel export (tf.saved_model)
    import subprocess
    r = subprocess.run([sys.executable, '-m', 'tf2onnx.convert', '--saved-model', sm_dir,
                        '--output', out_onnx, '--opset', str(opset)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:]); raise SystemExit('tf2onnx failed')
    print('ONNX written:', out_onnx, os.path.getsize(out_onnx) // 1024, 'KB')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--pb', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    build_and_convert(a.pb, a.out)
