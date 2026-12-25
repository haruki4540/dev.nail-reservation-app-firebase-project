"""構えから、各部品の位置と向きを決める。計算は試作の rig と同じ。"""
import math
from mathutils import Matrix, Vector, Quaternion
from kit import T, RX, RY, RZ

IDLE = dict(rh=(1.55, .42, -.95), bd=(-.12, .42, -1), lh=(-1.5, .5, -.75), tw=.12, tp=-.06, tr=0, hL=.42, kL=-.75, sL=.1, hR=-.12, kR=-.55, sR=.16, bp=-.05, br=0, by=0, ft=-.35, wg=.1, hy=0, hp=0, bend=(.75, -.8, .55))
POSE = {
    'idle': {}, 'stand': dict(rh=(1.62, -.35, -.35), bd=(.1, -.62, -.78), lh=(-1.6, -.35, -.3), tw=-.05, tp=0, hL=.06, kL=-.1, sL=.1, hR=.02, kR=-.1, sR=.14, bp=0, ft=.06, wg=.55),
    'slash': dict(rh=(.0, 1.2, -1.95), bd=(-.35, -.05, -1), lh=(-1.6, .9, .1), tw=.45, tp=-.3, tr=.1, hL=.75, kL=-1.05, hR=-.45, kR=-.5, bp=-.32, wg=.6),
    'ready': dict(rh=(1.5, 1.05, -.95), bd=(-.35, .72, -.6), lh=(-1.35, .35, -1.15), tw=.3, tp=-.1, hL=.62, kL=-.95, sL=.16, hR=-.3, kR=-.6, sR=.22, bp=-.12, ft=-.1, wg=.7),
}


def yxz(x, y, z): return RY(y) @ RX(x) @ RZ(z)
def basis(x, y, z, o): return Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))
def orient(d, xa, o):
    y = -d; x = (xa - y * xa.dot(y)).normalized(); return basis(x, y, x.cross(y), o)


def leg(W, n, root, D, h, sp, k, ft, m=0, yaw=0):
    """n は部品名の終わり。h 股、sp 開き、k ひざ、m かかと(逆関節の時)、ft 足首。"""
    W['th' + n] = root @ RY(yaw) @ RX(h) @ RZ(sp); W['sn' + n] = W['th' + n] @ T(0, -D['thigh'], 0) @ RX(k); e = W['sn' + n] @ T(0, -D['shin'], 0)
    if 'meta' in D: W['mt' + n] = e @ RX(m); e = W['mt' + n] @ T(0, -D['meta'], 0)
    W['ft' + n] = e @ RX(ft)


def solve(D, P):
    """D は機体の寸法。指定がない所はアルトの値を使う。"""
    D = {**dict(hip=(.46, -.2, 0), thigh=1.3, shin=1.52, waist=.26, neck=(0, 1.76, -.04), sho=(1.12, 1.28, 0), up=1.05, fo=1.34, lj=(0, -1.2, .5), tj=(.72, 1.02, .92)), **D}
    W = {}; W['pelvis'] = yxz(P['bp'], P['by'], P['br']); cl = T(0, D['waist'], 0) @ yxz(P['tp'], P['tw'], P['tr']); W['chest'] = W['pelvis'] @ cl; ch = W['chest']; w = P['wg']
    W['head'] = ch @ T(*D['neck']) @ RX(-P['tp'] * .8 - P['bp'] * .6 + P['hp']) @ RY(-P['tw'] * .85 + P['hy']) @ RZ(-P['tr'] * .5); W['nose'] = ch @ T(0, 1.3, 1.72) @ RX(math.pi * .96)
    for n, s in (('L', -1), ('R', 1)):
        x, y, z = D['hip']; leg(W, n, W['pelvis'] @ T(s * x, y, z), D, P['h' + n], s * P['s' + n], P['k' + n], P.get('f' + n, P['ft']), P.get('m' + n, 0), -s * P.get('y' + n, 0))
        W['lj' + n] = W['sn' + n] @ T(*D['lj']) @ RX(math.pi / 2); W['tj' + n] = ch @ T(s * D['tj'][0], *D['tj'][1:]) @ RX(w * .12)
        for i in (0, 1): W[f'w{i}{n}'] = ch @ T(s * (.52 + i * .1), 1.42 - i * .3, .92) @ RZ(-s * (.42 + i * .75 + w * (.18 + i * .12)))
        sh = Vector((s * D['sho'][0], *D['sho'][1:])); hd = cl.inverted() @ Vector(P['lh'] if n == 'L' else P['rh']); d = hd - sh; a, b = D['up'], D['fo']; l = min(max(d.length, .5), (a + b) * .987); d.normalize()
        q = P['bend']; m = Vector((s * q[0], q[1], q[2])); m = (m - d * m.dot(d)).normalized(); ca = max(-1, min(1, (a * a + l * l - b * b) / (2 * a * l))); va = d * ca + m * math.sqrt(1 - ca * ca)
        el = sh + va * a; vb = (sh + d * l - el).normalized(); vc = va.cross(vb).normalized(); up = orient(va, vc, sh); W['up' + n] = ch @ up; W['fo' + n] = ch @ orient(vb, vc, el)
        W['sh' + n] = ch @ T(*sh) @ Quaternion().slerp(up.to_quaternion(), .38).to_matrix().to_4x4()
        g = P['bd'] if s > 0 else P.get('bl')    # 剣の向き。bl があれば左手にも持つ
        if g:
            z = -(cl.to_quaternion().inverted() @ Vector(g).normalized()); y = -vb; y = (y - z * y.dot(z)).normalized(); W['blade' if s > 0 else 'bladeL'] = ch @ basis(y.cross(z), y, z, el + vb * b)
    return W
