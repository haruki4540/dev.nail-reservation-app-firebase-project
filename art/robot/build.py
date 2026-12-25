"""使い方: blender -b --factory-startup -P art/robot/build.py -- 出力先 [--pose 構え] [--view 見る向き] [--size 幅x高さ] [--spp 数] [--space] [--lite] [--glb 書き出すファイル]"""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import kit, alto, look
from kit import T, RX, RY, RZ

av = sys.argv[sys.argv.index('--') + 1:]; out = av[0]
opt = lambda k, d: av[av.index(k) + 1] if k in av else d
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
kit.Part.lite = '--lite' in av; t0 = time.time(); mats = look.materials(); OB = {}
for n, p, two in alto.parts():
    if two == 1:
        items = [[b.copy(), *r] for b, *r in p.items]; OB[n + 'R'] = p.build(mats); q = kit.Part(n + 'L'); q.items = items; OB[n + 'L'] = q.build(mats, True)
    else: OB[n] = p.build(mats, two == -1)
root = bpy.data.objects.new('root', None); bpy.context.collection.objects.link(root); root.matrix_world = RX(math.pi / 2)
tri = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in OB.values()); print('三角形', tri, '組み立て', round(time.time() - t0, 1), '秒')

# ── 構え。試作の rig と同じ計算
KEYS = ['tw', 'tp', 'tr', 'hL', 'kL', 'sL', 'hR', 'kR', 'sR', 'bp', 'br', 'by', 'ft', 'wg']
IDLE = dict(rh=(1.55, .42, -.95), bd=(-.12, .42, -1), lh=(-1.5, .5, -.75), tw=.12, tp=-.06, tr=0, hL=.42, kL=-.75, sL=.1, hR=-.12, kR=-.55, sR=.16, bp=-.05, br=0, by=0, ft=-.35, wg=.1)
POSE = {
    'idle': {}, 'stand': dict(rh=(1.62, -.35, -.35), bd=(.1, -.62, -.78), lh=(-1.6, -.35, -.3), tw=-.05, tp=0, hL=.06, kL=-.1, sL=.1, hR=.02, kR=-.1, sR=.14, bp=0, ft=.06, wg=.55),
    'slash': dict(rh=(.0, 1.2, -1.95), bd=(-.35, -.05, -1), lh=(-1.6, .9, .1), tw=.45, tp=-.3, tr=.1, hL=.75, kL=-1.05, hR=-.45, kR=-.5, bp=-.32, wg=.6),
    'ready': dict(rh=(1.5, 1.05, -.95), bd=(-.35, .72, -.6), lh=(-1.35, .35, -1.15), tw=.3, tp=-.1, hL=.62, kL=-.95, sL=.16, hR=-.3, kR=-.6, sR=.22, bp=-.12, ft=-.1, wg=.7),
}[opt('--pose', 'ready')]
P = {**IDLE, **POSE}
def yxz(x, y, z): return RY(y) @ RX(x) @ RZ(z)
def basis(x, y, z, o): return Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))
def orient(d, xa, o):
    y = -d; x = (xa - y * xa.dot(y)).normalized(); return basis(x, y, x.cross(y), o)
W = {}; W['pelvis'] = yxz(P['bp'], P['by'], P['br']); cl = T(0, .26, 0) @ yxz(P['tp'], P['tw'], P['tr']); W['chest'] = W['pelvis'] @ cl; ch = W['chest']; w = P['wg']
W['head'] = ch @ T(0, 1.76, -.04) @ RX(-P['tp'] * .8 - P['bp'] * .6) @ RY(-P['tw'] * .85) @ RZ(-P['tr'] * .5); W['nose'] = ch @ T(0, 1.3, 1.72) @ RX(math.pi * .96)
for n, s in (('L', -1), ('R', 1)):
    W['th' + n] = W['pelvis'] @ T(s * .46, -.2, 0) @ RX(P['h' + n]) @ RZ(s * P['s' + n]); W['sn' + n] = W['th' + n] @ T(0, -1.3, 0) @ RX(P['k' + n]); W['ft' + n] = W['sn' + n] @ T(0, -1.52, 0) @ RX(P['ft'])
    W['lj' + n] = W['sn' + n] @ T(0, -1.2, .5) @ RX(math.pi / 2); W['tj' + n] = ch @ T(s * .72, 1.02, .92) @ RX(w * .12)
    for i in (0, 1): W[f'w{i}{n}'] = ch @ T(s * (.52 + i * .1), 1.42 - i * .3, .92) @ RZ(-s * (.42 + i * .75 + w * (.18 + i * .12)))
    sh = Vector((s * 1.12, 1.28, 0)); hd = cl.inverted() @ Vector(P['lh'] if n == 'L' else P['rh']); d = hd - sh; l = min(max(d.length, .5), 2.36); d.normalize()
    m = Vector((s * .75, -.8, .55)); m = (m - d * m.dot(d)).normalized(); a, b = 1.05, 1.34; ca = max(-1, min(1, (a * a + l * l - b * b) / (2 * a * l))); va = d * ca + m * math.sqrt(1 - ca * ca)
    el = sh + va * a; vb = (sh + d * l - el).normalized(); vc = va.cross(vb).normalized(); up = orient(va, vc, sh); W['up' + n] = ch @ up; W['fo' + n] = ch @ orient(vb, vc, el)
    q = up.to_quaternion(); from mathutils import Quaternion; W['sh' + n] = ch @ T(*sh) @ Quaternion().slerp(q, .38).to_matrix().to_4x4()
    if s > 0:
        z = -(cl.to_quaternion().inverted() @ Vector(P['bd']).normalized()); y = -vb; y = (y - z * y.dot(z)).normalized(); W['blade'] = ch @ basis(y.cross(z), y, z, el + vb * b)
for n, o in OB.items(): o.parent = root; o.matrix_basis = W[n]

if '--glb' in av:
    look.flat(mats); bpy.ops.export_scene.gltf(filepath=opt('--glb', ''), export_format='GLB', export_apply=True)
W_, H_ = map(int, opt('--size', '720x900').split('x')); look.scene(opt('--view', 'front'), W_, H_, int(opt('--spp', '32')), '--space' in av)
bpy.context.scene.render.filepath = os.path.abspath(out); t0 = time.time(); bpy.ops.render.render(write_still=True); print('描画', round(time.time() - t0, 1), '秒', out)
