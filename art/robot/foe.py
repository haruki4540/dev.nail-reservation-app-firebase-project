"""敵に共通する部品。敵は顔を持たず、胸の奥に緑の核がある。"""
import math
from mathutils import Vector, Matrix
from kit import Part, T, RX, RY, RZ, SC, H, P, wrap, _loft, _bevel
from alto import side, HP

SWORD = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))    # y は切っ先の向き、z は刃の幅


def scaled(p, fn, M):
    """別の部品として作り、大きさと位置を変えて取り込む。"""
    q = Part(p.name + 'q'); fn(q)
    for bm, m, _, small in q.items: p.put(bm, m, M)[3] = small


def core(p, y, z, r=.16):
    """核。黒いくぼみの中で光り、細い輪が囲む。"""
    p.ball(r, 'glow', T(0, y, z)); p.ball(r * .55, 'hot', T(0, y, z - r * .55))
    for k, a in ((1.35, .0), (1.62, .5)): p.lathe([(r * k, -.018), (r * (k + .1), -.012), (r * (k + .1), .012), (r * k, .018)], 'gun', T(0, y, z) @ RX(HP + a), 32)


def ribs(p, rows, a0=16, a1=112, t=.05, mat='white', h=.12, drop=.1):
    """左右からあばらのように核を囲む板。rows は (y, 半径x, 半径z)。"""
    for s in (1, -1):
        for i, (y, rx, rz) in enumerate(rows):
            p.skin(wrap((y, 0, 0, rx * .97, rz * .96, a0 + 5, a1, t), (y + h, 0, 0, rx, rz, a0, a1, t), (y + h * 1.5, 0, 0, rx * .97, rz * .95, a0 + 8, a1, t), n=7, ridge=.02, s=s), mat, r=.012)


def spline(pts, n):
    """点をなめらかにつなぐ。1区間を n 個に分ける。"""
    pts = [Vector(q) for q in pts]; Q = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]; r = []
    for i in range(len(pts) - 1):
        a, b, d, e = Q[i:i + 4]
        for j in range(n): f = j / n; r.append((b * 2 + (d - a) * f + (a * 2 - b * 5 + d * 4 - e) * f * f + (b * 3 - a - d * 3 + e) * f ** 3) / 2)
    return r + [pts[-1]]


def ribbon(p, pts, w0, w1, mat, up=(0, 1, 0), twist=0., n=12, t=.02, gap=.12, edge=None):
    """布のようにたなびく帯。短い板を並べて作る。"""
    m = n * 4; f = spline(pts, 24); c = [f[round(k / m * (len(f) - 1))] for k in range(m + 1)]
    def ring(x):
        x = min(max(x, 0), m); i = min(int(x), m - 1); q = c[i].lerp(c[i + 1], x - i); d = (c[min(i + 2, m)] - c[max(i - 1, 0)]).normalized(); g = x / m
        u = Vector(up); u = (u - d * u.dot(d)).normalized(); u = Matrix.Rotation(twist * g, 3, d) @ u; v = d.cross(u); w = (w0 + (w1 - w0) * g) * (1 if g < .8 else max(.02, (1 - g) / .2) ** .8); th = t * (1 - .5 * g)
        return [q - u * w, q - u * w * .1 + v * th, q + u * w, q - u * w * .1 - v * th]
    ph = p.rnd.random()
    for k in range(n):
        a, b = k * 4 + 4 * gap / 2, k * 4 + 4 - 4 * gap / 2; bm = _loft([ring(a + (b - a) * j / 4) for j in range(5)]); _bevel(bm, .005, 1); _sway(bm, c, a, b, ph); p.put(bm, edge if edge and k % 4 == 3 else mat)
    p.rod(c[0], c[2], w0 * .3, 'dark')


def _sway(bm, c, a, b, ph):
    """揺れの強さ(根元が0、先が1)と、帯ごとのずれを頂点に持たせる。ゲームの側で、この値を使って揺らす。"""
    s, q = bm.verts.layers.float.new('sway'), bm.verts.layers.float.new('phase'); n = len(c) - 1; ks = range(max(0, int(a) - 1), min(n, int(b) + 2) + 1)
    for v in bm.verts: v[s] = min(ks, key=lambda k: (c[k] - v.co).length) / n; v[q] = ph


def jet(p, r, l, M, petals):
    """噴射口。敵の光は核1つだけにするので、奥を光らせない。噴く時の炎はゲームの側で足す。"""
    n = len(p.items); p.nozzle(r, l, M, petals)
    for it in p.items[n:]: it[1] = {'hot': 'black', 'glow': 'gun'}.get(it[1], it[1])


def mitt(p, y=-1.4, mat='ink'):
    """手。指を曲げて柄を握る形。"""
    p.cyl(.075, .16, 'gun', T(0, y + .28, 0)); p.armor([P(y, (-.1, -.11), (.1, -.11), (.1, .11), (-.1, .11)), P(y + .22, (-.09, -.1), (.1, -.1), (.1, .1), (-.09, .1))], 'dark', r=.03, panel=0)
    p.skin([P(y - .02, (.09, -.11), (.15, -.02), (.13, .11), (.08, .1)), P(y + .28, (.08, -.1), (.14, 0), (.1, .11), (.07, .09))], mat, r=.01)
    for i in range(4):
        z = -.1 + i * .066; p.box(.062, .14, .056, 'gun', T(.07, y - .05, z) @ RZ(.25), .012); p.box(.14, .06, .054, 'dark', T(-.02, y - .115, z) @ RZ(-.1), .012); p.box(.052, .09, .052, 'gun', T(-.1, y - .05, z) @ RZ(-.2), .012)
    p.box(.065, .16, .068, 'gun', T(-.115, y + .07, -.13) @ RZ(-.3) @ RX(.4), .012)


def ground(W):
    """足の裏の高さ。"""
    return min(W['ftL'].translation.y, W['ftR'].translation.y) - .36


def edge(p, M, rows, mat, t=.03):
    """うねる刃。rows は (y, 中心z, 半幅)。"""
    def ring(y, z, w): return [M @ Vector(q) for q in ((0, y, z - w), (t * min(1, w * 9), y, z + w * .25), (0, y, z + w), (-t * min(1, w * 9), y, z + w * .25))]
    q = spline(rows, 8); bm = _loft([ring(*v) for v in q]); p.put(bm, mat)
