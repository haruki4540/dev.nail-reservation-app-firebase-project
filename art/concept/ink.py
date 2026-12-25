"""下敷き(art/robot/build.py --passes)から、ペンと塗りの絵を描く。必要なもの: numpy, scipy, Pillow, OpenEXR, oidn"""
import numpy as np, OpenEXR
from scipy import ndimage as ni
from PIL import Image


def load(path):
    ch = {}
    for p in OpenEXR.File(path, separate_channels=True).parts:
        for k, c in p.channels.items(): ch[k.split('.', 1)[-1] if k.startswith('ViewLayer') else k] = np.asarray(c.pixels, dtype=np.float32)
    return ch


def noise(h, w, s, seed):
    r = np.random.default_rng(seed); a = r.normal(size=(int(h / s) + 4, int(w / s) + 4)); z = ni.zoom(a, s, order=3)[:h, :w]; return (z - z.mean()) / z.std()


def denoise(a):
    try:
        import oidn
        a = np.ascontiguousarray(np.repeat(a[..., None], 3, 2)); o = np.zeros_like(a); d = oidn.NewDevice(); oidn.CommitDevice(d); f = oidn.NewFilter(d, 'RT'); h, w = a.shape[:2]
        oidn.SetSharedFilterImage(f, 'color', a, oidn.FORMAT_FLOAT3, w, h); oidn.SetSharedFilterImage(f, 'output', o, oidn.FORMAT_FLOAT3, w, h); oidn.SetFilterBool(f, 'hdr', True) if hasattr(oidn, 'SetFilterBool') else 0; oidn.CommitFilter(f); oidn.ExecuteFilter(f); return o.mean(2)
    except ImportError: return ni.gaussian_filter(a, .8)


def hexc(s): return np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype=np.float32)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def draw(base, pal, names, seed=1, ink='#14151c', k=1.0, shade='#4a4f78', warm='#fff3df', hatch=1.0):
    """pal は 質感の名前→色。戻り値は (色, 透明度)。k は線の太さ。"""
    L = load(base + '_line.exr'); C = load(base + '_clay.exr'); h, w = L['Depth.Z'].shape
    al = L['Combined.A'] > .5; z = np.where(al, L['Depth.Z'], 1e3); N = np.stack([L['Normal.' + c] for c in 'XYZ'], 2)
    mi = np.rint(L['IndexMA.X']).astype(int); oi = np.rint(L['IndexOB.X']).astype(int); pv = L.get('pv.V', L.get('pv.X')); idm = oi * 1000 + np.rint(pv * 999)
    c = denoise(C['Combined.R']); lit = ni.zoom(c, (h / c.shape[0], w / c.shape[1]), order=1)
    glow = np.isin(mi, [names.index(n) + 1 for n in ('glow', 'hot')])

    # 線の元。外形、重なり、部品の境、面の折れ
    def nb(a, dy, dx):
        q = np.roll(a, (dy, dx), (0, 1))
        for i, d in ((0, dy), (1, dx)):
            if d: ix = [slice(None)] * 2; ix[i] = slice(0, d) if d > 0 else slice(d, None); q[tuple(ix)] = a[tuple(ix)]
        return q
    D4 = ((0, 1), (1, 0), (1, 1), (1, -1)); out = np.zeros((h, w), bool); ov = out.copy(); pt = out.copy(); cr = np.zeros((h, w), np.float32)
    for dy, dx in D4:
        q = nb(z, dy, dx); a2 = nb(al, dy, dx); out |= al != a2; both = al & a2
        q2 = nb(z, -dy, -dx); lin = np.abs(2 * z - q - q2); ov |= both & (lin > .07) & (lin > 2.5 * np.minimum(np.abs(z - q), np.abs(z - q2)))   # 傾いた曲面では線を出さない
        pt |= both & (nb(idm, dy, dx) != idm); cr = np.maximum(cr, np.where(both, 1 - (N * nb(N, dy, dx)).sum(2), 0))
    TH = (.27, .5, max(1.0, np.percentile(lit[al], 90))); rng = seed * 10;     # 空からの光だけが当たる面は .44 まで
    u = min(h, w) / 1500 * k
    def stroke(m, r, sd, wob=1.2, brk=0.):
        """線に太さ、ゆれ、かすれを付ける。"""
        d = ni.distance_transform_edt(~m); yy, xx = np.mgrid[:h, :w].astype(np.float32); a = noise(h, w, 60 * u + 8, sd) * wob * u; b = noise(h, w, 60 * u + 8, sd + 1) * wob * u
        d = ni.map_coordinates(d, [yy + a, xx + b], order=1, mode='nearest'); t = r * u * (1 + .45 * noise(h, w, 90 * u + 8, sd + 2)); o = np.clip(t - d + .6, 0, 1)
        return o * (smooth(-1.6 + brk, -.6 + brk, noise(h, w, 34 * u + 6, sd + 3)) if brk else 1)
    dark = np.array([.25 if names[i - 1] in ('ink', 'dark', 'black', 'glass', 'gun') else 1. for i in range(1, len(names) + 1)] + [1.])[np.clip(mi, 1, len(names)) - 1]
    ln = np.maximum.reduce([stroke(out, 2.3, rng), stroke(ov, 1.5, rng + 4), stroke(pt & ~ov, .95, rng + 8, brk=.2) * .9, stroke(cr > .10, .55, rng + 12, brk=.7) * .6 * np.where(al, 1, 0)])
    ln = np.maximum(ln, stroke(out | ov, .5, rng + 16, wob=3.2, brk=1.0) * .55)   # 描き直しの細い線

    # 塗り
    P = np.stack([hexc(pal[n]) for n in names] + [np.ones(3, np.float32)]); base_c = P[np.where(al, mi - 1, len(names))]
    lum = lit + .012 * noise(h, w, 22 * u + 4, rng + 20)
    s1, s2 = 1 - smooth(TH[1], TH[1] + .07, lum), 1 - smooth(TH[0], TH[0] + .07, lum)     # 影、濃い影
    s1 *= al; s2 *= al; sh = hexc(shade); wm = hexc(warm)
    col = base_c * (1 - .10 * noise(h, w, 130 * u + 10, rng + 21)[..., None] * .4)
    col = col * (1 - s1[..., None] * (1 - (sh * .75 + .30))); col = col * (1 - s2[..., None] * (1 - (sh * .8 + .12)))
    hi = smooth(TH[2], TH[2] + .15, lum); col = col + (wm - col) * (hi * .55)[..., None]
    # 照り返し: 影の中で下や後ろを向いた面を青く起こす
    rf = np.clip(-N[..., 2] * .8 + .1, 0, 1) * s1; col += (hexc('#7fb4e8') * .20)[None, None] * rf[..., None] * (.3 + base_c)
    met = np.isin(mi, [names.index(n) + 1 for n in ('gun', 'steel', 'dark', 'glass', 'ink', 'ink2')])
    # 金属と黒い面には、明暗の強い帯を入れる
    rx = N[..., 2] * .9 + N[..., 0] * .35 + .12 * noise(h, w, 80 * u + 8, rng + 23); bd = smooth(.46, .56, rx) * (1 - smooth(.72, .8, rx)); col += (np.array([.62, .70, .82], np.float32) * .42 * (bd * met * al * (1 - s2))[..., None])

    # 斜線。影の中に、向きをそろえて引く
    yy, xx = np.mgrid[:h, :w].astype(np.float32); wv = noise(h, w, 70 * u + 8, rng + 25) * 2.2 * u
    def lines(ang, gap, wd): t = (xx * np.cos(ang) + yy * np.sin(ang) + wv) / (gap * u); f = np.abs(t - np.rint(t)) * gap * u; return np.clip(wd * u - f + .5, 0, 1)
    ha = lines(.75, 9, .55) * smooth(.15, .7, s1) * smooth(-.5, .5, noise(h, w, 55 * u + 8, rng + 26)) * .42 + lines(1.0, 7, .6) * s2 * .5
    ln = np.maximum(ln, ha * hatch * al * dark)

    # 角のハイライト。光の側の折れ目に白い線
    e = cr > .10; hl = stroke(e & al & ~ov & ~out, .8, rng + 30, brk=.5) * al * smooth(TH[1], TH[1] + .2, ni.maximum_filter(lit, 5)) * np.where(np.isin(mi, [names.index(n) + 1 for n in ('black',)]), 0, 1)
    sp = np.roll(hl, (int(2 * u) + 1, int(2 * u) + 1), (0, 1)) * al
    ic = hexc(ink); lc = np.where((dark < 1)[..., None], ic * .55, ic + (base_c * .25)); lc = np.where(al[..., None], lc, ic)
    a = np.maximum(al.astype(np.float32), ln); col = col * (1 - ln[..., None]) + lc * ln[..., None]; col = col + (1 - col) * (sp * .75 * (1 - ln))[..., None]

    # 光る所
    gc = hexc(pal['glow']); g = glow & al; col = np.where(g[..., None], gc * .45 + .55, col); hl_ = g.astype(np.float32); bl = sum(ni.gaussian_filter(hl_, s * u) * q for s, q in ((4, .9), (14, 1.4), (45, 2.0)))
    col = 1 - (1 - np.clip(col, 0, 1)) * (1 - np.clip(bl[..., None] * gc * .9, 0, 1)); a = np.maximum(a, np.clip(bl * .55, 0, 1) * (1 - al))
    return np.clip(col, 0, 1), a


def paper(h, w, c='#eceae4', seed=5):
    p = np.ones((h, w, 3), np.float32) * hexc(c); r = np.random.default_rng(seed); return p * (1 + .012 * ni.gaussian_filter(r.normal(size=(h, w)), .8)[..., None] + .008 * noise(h, w, 160, seed)[..., None])


def over(bg, fg, x=0, y=0):
    c, a = fg; h, w = a.shape; H, W = bg.shape[:2]; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H); a = a[y0 - y:y1 - y, x0 - x:x1 - x, None]; bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * (1 - a) + c[y0 - y:y1 - y, x0 - x:x1 - x] * a; return bg


def save(img, path, s=1.0):
    i = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)); i.resize((int(i.width * s), int(i.height * s)), Image.LANCZOS).save(path)
