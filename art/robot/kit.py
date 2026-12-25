"""ロボットの部品を作る道具。座標は試作と同じで、上が+Y、前が-Z、右が+X。"""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MATS = ['white', 'ink', 'accent', 'dark', 'gun', 'steel', 'glow', 'black', 'glass', 'hot', 'grey', 'ink2']
ALT = {'white': 'grey', 'ink': 'ink2', 'accent': 'accent', 'gun': 'dark', 'dark': 'gun'}   # 段差を付けた面の色


def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def RX(a): return Matrix.Rotation(a, 4, 'X')
def RY(a): return Matrix.Rotation(a, 4, 'Y')
def RZ(a): return Matrix.Rotation(a, 4, 'Z')
def SC(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))


def S(y, x0, x1, z0, z1, c=.25):
    """高さ y の八角の断面。x0〜x1、z0〜z1 の箱の角を c の割合で落とす。"""
    cx, cz = (x1 - x0) / 2 * c, (z1 - z0) / 2 * c
    return [Vector(p) for p in ((x1, y, z0 + cz), (x1, y, z1 - cz), (x1 - cx, y, z1), (x0 + cx, y, z1),
                                (x0, y, z1 - cz), (x0, y, z0 + cz), (x0 + cx, y, z0), (x1 - cx, y, z0))]


def C(y, w, z0, z1, c=.25): return S(y, -w, w, z0, z1, c)


def H(y, *pts):
    """左右対称の断面。pts は右半分の (x, z) を前から後ろへ。x が 0 の点は中央の稜線になる。"""
    return [Vector((x, y, z)) for x, z in pts] + [Vector((-x, y, z)) for x, z in reversed(pts) if x > 1e-6]


def P(y, *pts): return [Vector((x, y, z)) for x, z in pts]


# 断面を前後(+Z)へつなぐ時に使う。断面の (x, z) が、(x, 高さ) になる
ALONG = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def flow(secs, k=5):
    """断面の間をなめらかな曲線で補う。縦の稜線は鋭いまま、長さ方向だけが流れる形になる。"""
    ys = [s[0].y for s in secs]; n = len(secs); out = []
    def tan(f):
        d = [(f[i + 1] - f[i]) / (ys[i + 1] - ys[i]) for i in range(n - 1)]
        return [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    tr = [[tan([s[j][c] for s in secs]) for c in (0, 2)] for j in range(len(secs[0]))]
    for i in range(n - 1):
        h = ys[i + 1] - ys[i]
        for q in range(k + (i == n - 2)):
            t = q / k; a, b, c, d = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, 3 * t * t - 2 * t ** 3, t ** 3 - t * t
            f = lambda j, e: a * secs[i][j][(0, 2)[e]] + b * h * tr[j][e][i] + c * secs[i + 1][j][(0, 2)[e]] + d * h * tr[j][e][i + 1]
            out.append([Vector((f(j, 0), ys[i] + h * t, f(j, 1))) for j in range(len(secs[0]))])
    return out


def wrap(*rows, t=.05, n=5, ridge=.12, s=1):
    """手足に巻く殻の断面。行は (y, 中心x, 中心z, 半径x, 半径z, 始めの角度, 終わりの角度[, 厚み])。角度は度で、0が前、90が外、180が後ろ。"""
    out = []
    for y, cx, cz, rx, rz, a0, a1, *th in rows:
        th = th[0] if th else t; q = []
        for i in range(n):
            u = i / (n - 1); a = math.radians(a0 + (a1 - a0) * u); k = 1 + ridge * (1 - abs(2 * u - 1)); q.append((s * (cx + math.sin(a) * rx * k), y, cz - math.cos(a) * rz * k))
        for i in reversed(range(n)):
            u = i / (n - 1); a = math.radians(a0 + (a1 - a0) * u); k = (1 + ridge * (1 - abs(2 * u - 1))) - th / max(rx, rz); q.append((s * (cx + math.sin(a) * rx * k), y, cz - math.cos(a) * rz * k))
        out.append([Vector(p) for p in q])
    return out


def _bevel(bm, r, seg=2, ang=.35, merge=True):
    if r <= 0: return
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if merge: bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges)
    e = [x for x in bm.edges if len(x.link_faces) == 2 and x.calc_face_angle(0) > ang]
    bmesh.ops.bevel(bm, geom=e, offset=r, offset_type='OFFSET', segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)


def _panel(bm, rnd, rate=.6, t=.022, d=.007):
    """広い面に一段の段差を付け、一部は色を変える。"""
    big = []
    for f in bm.faces:
        e = [x.calc_length() for x in f.edges]; a = f.calc_area()
        if len(e) < 4 or a < .02 or a / max(e) < t * 4.5 or sorted(e)[1] < t * 3 or rnd.random() > rate: continue
        big.append(f)
    for f in big:
        k = rnd.random(); bmesh.ops.inset_individual(bm, faces=[f], thickness=t * rnd.choice((1, 1, 1.6)), depth=-d if k < .7 else d)
        f.material_index = 1 if k < .4 else 0


def _loft(secs):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in s] for s in secs]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _split(bm, planes, gap):
    """平面で切り分け、板の間にすき間を作る。"""
    parts = [bm]
    for co, no in planes:
        no = Vector(no).normalized(); out = []
        for p in parts:
            for sgn in (1, -1):
                q = p.copy()
                bmesh.ops.bisect_plane(q, geom=q.verts[:] + q.edges[:] + q.faces[:], plane_co=Vector(co) + no * (gap / 2 * sgn), plane_no=no * sgn, clear_inner=True)
                if len(q.faces) < 3: q.free(); continue
                bmesh.ops.holes_fill(q, edges=[e for e in q.edges if e.is_boundary], sides=0)
                bmesh.ops.recalc_face_normals(q, faces=q.faces)
                out.append(q)
            p.free()
        parts = out
    return parts


class Part:
    """1つの関節に付く部品のまとまり。items は [形, 質感, 文字の向き, 小物か]。"""
    lite = False    # 真にすると、小物、面の段差、角の丸めを減らした軽い形になる

    def __init__(self, name): self.name, self.items, self.rnd = name, [], random.Random(name)

    def put(self, bm, mat, M=None):
        if M: bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        if M and M.determinant() < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        self.items.append([bm, mat, None, False]); return self.items[-1]

    # ── 装甲板。cuts の平面で分割して継ぎ目を作り、中に暗い芯を入れる
    def armor(self, secs, mat='white', M=None, cuts=(), gap=.014, r=.018, core=True, seg=2, panel=.6, smooth=False):
        got = []
        if cuts and core:
            # 断面ごとに縮める。全体を縮めると、反った形では芯がはみ出す
            q = []; y0, y1 = secs[0][0].y, secs[-1][0].y
            for s in secs:
                c = sum(s, Vector()) / len(s); y = min(max(s[0].y, y0 + (y1 - y0) * .015), y1 - (y1 - y0) * .015); m = min(.012, *(max(abs(p[k] - c[k]) for p in s) * .4 for k in (0, 2)))
                if smooth: q.append([Vector((c.x + (p.x - c.x) * .88, y, c.z + (p.z - c.z) * .88)) for p in s]); continue
                q.append([Vector((p.x - math.copysign(min(m, abs(p.x - c.x)), p.x - c.x), y, p.z - math.copysign(min(m, abs(p.z - c.z)), p.z - c.z))) for p in s])
            self.put(_loft(q), 'black', M)
        for bm in _split(_loft(secs), cuts, gap):
            _bevel(bm, r * .62, 1 if self.lite else seg, .45 if smooth else .35, not smooth); extra = self._small(bm, mat) if panel and not self.lite else []
            if not self.lite: _panel(bm, self.rnd, panel)
            got.append(self.put(bm, mat, M)); n = len(self.items)
            for fn in extra: fn(M or Matrix())
            for it in self.items[n:]: it[3] = True
        return got

    def _small(self, bm, mat):
        """広い面にボルト、点検口、注意書きを置く。"""
        out, R = [], self.rnd
        for f in bm.faces:
            e = [x.calc_length() for x in f.edges]; a = f.calc_area(); long = max(e); wide = a / long
            if len(e) < 4 or a < .03 or wide < .13: continue
            n = f.normal.copy(); u = max(f.edges, key=lambda x: x.calc_length()); u = (u.verts[1].co - u.verts[0].co).normalized()
            if abs(u.y) > .7 and u.y < 0: u = -u
            v = n.cross(u).normalized(); c = f.calc_center_median()
            F = Matrix(((u.x, v.x, -n.x, c.x), (u.y, v.y, -n.y, c.y), (u.z, v.z, -n.z, c.z), (0, 0, 0, 1)))
            if F.determinant() < 0: F = F @ SC(1, -1, 1)
            if F.col[1].y < -.01: F = F @ RZ(math.pi)
            k = R.random()
            if k < .5:
                for q in [x.co.copy() for x in f.verts][::2]:
                    d = c - q
                    if d.length < .09: continue
                    P = F.copy(); P.translation = q + d.normalized() * .055
                    out.append(lambda M, P=P: self.cyl(.011, .012, 'steel', M @ P @ RX(math.pi / 2), 6, .002))
            if R.random() < .45 and long > .24:
                w, h, x = R.choice(((.1, .055), (.07, .07), (.14, .03))) + (R.choice((-1, 1)) * long * .2,)
                out.append(lambda M, P=F @ T(x, wide * R.uniform(-.12, .12), -.002), w=w, h=h, m=R.choice(('grey', 'gun', 'dark', mat)): (self.box(w + .012, h + .012, .006, 'black', M @ P, 0), self.box(w, h, .014, m, M @ P, .003)))
            if R.random() < .4 and mat != 'accent':
                s = R.choice(('CAUTION', 'NO STEP', 'REP-01', 'LOCK', 'VENT', 'A-7')); z = min(.036, wide * .16)
                out.append(lambda M, P=F @ T(-long * .12, -wide * .27, -.0045), s=s, z=z, m='accent' if s == 'CAUTION' else 'gun' if mat in ('white', 'grey') else 'white': self.text(s, z, M @ P, m))
        return out

    def skin(self, secs, mat='white', M=None, cuts=(), gap=.012, r=.014, k=5, band=None):
        """流れる曲面の装甲。band を渡すと、切り分けた中で一番小さい板をその色にする。"""
        got = self.armor(flow(secs, 3 if self.lite else k), mat, M, cuts, gap, r, True, 2, 0, True)
        if band: min(got, key=lambda i: abs(i[0].calc_volume()))[1] = band
        return got

    def on(self, o, d, roll=0):
        """o から d の向きに当たった面の上の位置と向き。返す行列の -Z が外向き。"""
        o, d = Vector(o), Vector(d).normalized(); best = None
        for bm, m, t, small in self.items:
            if small: continue
            h, n, _, q = BVHTree.FromBMesh(bm).ray_cast(o, d)
            if h and (best is None or q < best[0]): best = (q, h, n)
        if not best: raise ValueError(f'{self.name}: {tuple(o)} から面に当たらない')
        z = best[2] if best[2].dot(d) > 0 else -best[2]; up = Vector((0, 1, 0)) if abs(z.y) < .9 else Vector((0, 0, 1)); x = up.cross(z).normalized(); y = z.cross(x); h = best[1]
        return Matrix(((x.x, y.x, z.x, h.x), (x.y, y.y, z.y, h.y), (x.z, y.z, z.z, h.z), (0, 0, 0, 1))) @ RZ(roll)

    def mark(self, s, size, o, d, mat='gun', roll=0):
        if not self.lite: self.text(s, size, self.on(o, d, roll) @ T(0, 0, -.002), mat); self.items[-1][3] = True

    def studs(self, d, pts, r=.011):
        if self.lite: return
        for o in pts: self.cyl(r, .012, 'gun', self.on(o, d) @ RX(math.pi / 2), 8, .002); self.items[-1][3] = True

    def hatch(self, w, h, o, d, mat='ink2', roll=0, c=.3):
        """小さな点検口。"""
        if self.lite: return
        M = self.on(o, d, roll); q = lambda w, h: [(-w / 2 + h * c, h / 2), (w / 2, h / 2), (w / 2 - h * c, -h / 2), (-w / 2, -h / 2)]
        self.plate(q(w + .014, h + .014), -.002, .03, 'black', M, 0); self.plate(q(w, h), -.006, .03, mat, M, .002)
        for it in self.items[-2:]: it[3] = True

    def strip(self, pts, w, mat='glow', n=6):
        """点をつなぐ細い光。"""
        for a, b in zip(pts, pts[1:]): self.rod(a, b, w, mat, n)

    # ── 多角形の板。pts は (x, y)、z0 が手前
    def plate(self, pts, z0, z1, mat='white', M=None, r=.012, top=1.0):
        bm = bmesh.new(); cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        a = [bm.verts.new((cx + (x - cx) * top, cy + (y - cy) * top, z0)) for x, y in pts]
        b = [bm.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
        bm.faces.new(a); bm.faces.new(b)
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); _bevel(bm, r)
        return self.put(bm, mat, M)

    def box(self, w, h, d, mat='dark', M=None, r=.008):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts); _bevel(bm, r, 1)
        return self.put(bm, mat, M)

    # ── 回転体。prof は (半径, y)
    def lathe(self, prof, mat='dark', M=None, n=28):
        if self.lite: n = max(8, n // 2)
        bm = bmesh.new(); rings = []
        for r, y in prof: rings.append([bm.verts.new((math.cos(i / n * math.tau) * r, y, math.sin(i / n * math.tau) * r)) for i in range(n)])
        for a, b in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        for r in (rings[0], rings[-1]): bm.faces.new(r)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.put(bm, mat, M)

    def cyl(self, r, h, mat='dark', M=None, n=24, ch=None, r2=None):
        ch = min(r, h) * .14 if ch is None else ch; r2 = r if r2 is None else r2
        return self.lathe([(0, -h / 2), (r - ch, -h / 2), (r, -h / 2 + ch), (r2, h / 2 - ch), (r2 - ch, h / 2), (0, h / 2)], mat, M, n)

    def axle(self, r, l, mat='dark', M=None, n=28): return self.cyl(r, l, mat, (M or Matrix()) @ RZ(math.pi / 2), n)

    # 関節の円盤。縁、溝、中心のボルトを付ける
    def hub(self, r, l, x, y=0, z=0, mat='gun', cap='dark'):
        for s in (-1, 1):
            M = T(x * s if x else 0, y, z) @ RZ(-math.pi / 2 * s)
            self.lathe([(0, 0), (r, 0), (r, l * .6), (r * .92, l * .8), (r * .72, l * .8), (r * .68, l * .55), (r * .3, l * .55), (r * .27, l * .9), (0, l * .9)], mat, M)
            for i in range(6): self.cyl(r * .06, .02, 'steel', M @ T(math.cos(i / 6 * math.tau) * r * .5, l * .56, math.sin(i / 6 * math.tau) * r * .5), 8)
            if not x: break

    def ball(self, r, mat='dark', M=None):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16 if self.lite else 24, v_segments=10 if self.lite else 14, radius=r); return self.put(bm, mat, M)

    def rod(self, a, b, r, mat='steel', n=14):
        a, b = Vector(a), Vector(b); d = b - a
        return self.cyl(r, d.length, mat, T(*((a + b) / 2)) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4(), n)

    def piston(self, a, b, r, k=.55):
        a, b = Vector(a), Vector(b); m = a.lerp(b, k)
        self.rod(a, m, r, 'gun'); self.rod(m, b, r * .6, 'steel'); self.rod(m.lerp(a, .08), m.lerp(b, .06), r * 1.2, 'dark')
        for p in (a, b): self.ball(r * 1.15, 'dark', T(*p))

    def hose(self, pts, r, mat='black', n=10, rib=True):
        pts = [Vector(p) for p in pts]; path = []
        P = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]; q = 4 if self.lite else 10; n = 6 if self.lite else n; rib = rib and not self.lite
        for i in range(1, len(P) - 2):
            for k in range(q):
                t = k / q; a, b, c, d = P[i - 1:i + 3]
                path.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
        path.append(pts[-1]); bm = bmesh.new(); rings = []; up = Vector((.3, .2, .93))
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); u = d.cross(up).normalized(); v = d.cross(u); k = r * (1.0 if not rib or i % 2 else .82)
            rings.append([bm.verts.new(p + u * math.cos(j / n * math.tau) * k + v * math.sin(j / n * math.tau) * k) for j in range(n)])
        for a, b in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return self.put(bm, mat)

    # ── 噴射口。M の +Y へ噴く
    def nozzle(self, r, l, M, petals=14):
        self.lathe([(r * .55, -l * .25), (r * .8, -l * .2), (r * .86, l * .05), (r, l * .12), (r * 1.02, l * .34), (r * .95, l * .4), (r * .9, l * .95), (r * .86, l), (r * .8, l), (r * .74, l * .55), (r * .5, l * .2), (0, l * .2)], 'dark', M, 36)
        self.lathe([(r * 1.03, l * .14), (r * 1.07, l * .16), (r * 1.07, l * .3), (r * 1.03, l * .32)], 'steel', M, 36)
        self.lathe([(0, l * .24), (r * .5, l * .24), (r * .56, l * .3), (0, l * .3)], 'hot', M, 24)
        self.lathe([(r * .77, l * .7), (r * .79, l * .74), (r * .76, l * .74)], 'glow', M, 36)
        for i in range(petals):
            a = i / petals * math.tau
            self.box(r * .26, l * .5, r * .07, 'gun', M @ RY(a) @ T(0, l * .68, r * .97) @ RX(-.05), .004)

    def bolt(self, M, r=.022):
        if self.lite: return
        self.cyl(r, .02, 'steel', M, 6, .003)

    # ── くり抜き。M は面の向き(手前が-Z)
    def recess(self, items, w, h, d, M, c=.2):
        inv = M.inverted()
        for it in [x for x in self.items if x[3]]:    # くり抜く場所に重なる小物を外す
            vs = [inv @ v.co for v in it[0].verts]
            if any(abs(v.x) < w / 2 + .035 and abs(v.y) < h / 2 + .035 and abs(v.z) < .07 for v in vs): self.items = [x for x in self.items if x is not it]
        k = min(w, h) * c; pts = [(-w / 2 + k, h / 2), (w / 2, h / 2), (w / 2, -h / 2 + k), (w / 2 - k, -h / 2), (-w / 2, -h / 2), (-w / 2, h / 2 - k)]
        tmp = Part('t'); tmp.plate(pts, -d, d, 'black', M, r=0); cut = _obj('cut', tmp.items[0][0])
        for it in items:
            o = _obj('tgt', it[0], 2); m = o.modifiers.new('b', 'BOOLEAN'); m.object = cut; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
            dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bm = bmesh.new(); bm.from_mesh(me); it[0] = bm; bpy.data.objects.remove(o)
        bpy.data.objects.remove(cut)

    def vent(self, items, w, h, M, n=4, d=.07, slat='gun', tilt=.6, back='black', frame=None):
        """通気口。装甲をくり抜き、奥に斜めの羽根を並べる。"""
        self.recess(items, w, h, d, M); self.box(w * 1.02, h * 1.02, .012, back, M @ T(0, 0, d - .012), 0)
        for i in range(n): self.box(w * .97, h / n * .3, d * .85, slat, M @ T(0, h * ((i + .5) / n - .5), d * .42) @ RX(tilt), .003)
        if frame:
            for sx, sy, bw, bh in ((0, .5, w + .04, .022), (0, -.5, w + .04, .022), (.5, 0, .022, h + .04), (-.5, 0, .022, h + .04)): self.box(bw, bh, .03, frame, M @ T(sx * (w + .02), sy * (h + .02), 0), .004)

    def light(self, w, h, M, items=None, mat='glow'):
        """細い光。溝の中に沈める。"""
        if items: self.recess(items, w + .022, h + .022, .03, M, .1)
        self.box(w + .02, h + .02, .01, 'black', M @ T(0, 0, .02), 0); self.box(w, h, .022, mat, M @ T(0, 0, .008), .003)

    def text(self, s, size, M, mat='dark', font=None):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0; cu.resolution_u = 2
        if font: cu.font = font
        o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bm = bmesh.new(); bm.from_mesh(me); bpy.data.objects.remove(o)
        self.put(bm, mat, M @ RY(math.pi))[2] = M

    def build(self, mats, mirror=False):
        out = bmesh.new(); out.faces.layers.float.new('pv'); out.verts.layers.float.new('sway'); out.verts.layers.float.new('phase'); rnd = random.Random(self.name)
        for bm, m, tm, _ in self.items:
            if mirror and tm: bmesh.ops.transform(bm, matrix=tm @ SC(-1, 1, 1) @ tm.inverted(), verts=bm.verts); bmesh.ops.reverse_faces(bm, faces=bm.faces)
            if mirror: bmesh.ops.scale(bm, vec=(-1, 1, 1), verts=bm.verts); bmesh.ops.reverse_faces(bm, faces=bm.faces)
            i0, i1 = MATS.index(m), MATS.index(ALT.get(m, m)); la = bm.faces.layers.float.new('pv'); v = rnd.random()
            for f in bm.faces: f.material_index = i1 if f.material_index == 1 else i0; f.smooth = True; f[la] = v
            me = bpy.data.meshes.new('tmp'); bm.to_mesh(me); out.from_mesh(me); bpy.data.meshes.remove(me); bm.free()
        me = bpy.data.meshes.new(self.name); out.to_mesh(me); out.free()
        for m in MATS: me.materials.append(mats[m])
        me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(38)
        o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o); return o


def _obj(name, bm, slots=1):
    me = bpy.data.meshes.new(name)
    for i in range(slots): me.materials.append(bpy.data.materials.get(f'_{i}') or bpy.data.materials.new(f'_{i}'))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
