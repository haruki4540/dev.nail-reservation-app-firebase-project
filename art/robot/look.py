"""質感、照明、カメラ。"""
import bpy, math
from mathutils import Vector


def _paint(name, col, rough=.34, metal=0., wear=1., coat=.35, bare=(.26, .27, .29), dirt=.45, var=.05):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    new = lambda t, **k: _set(N.new(t), k)
    co = new('ShaderNodeTexCoord'); big = new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 2.3; big.inputs['Detail'].default_value = 8; fine = new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 26; fine.inputs['Detail'].default_value = 6
    for q in (big, fine): L.new(co.outputs['Object'], q.inputs['Vector'])
    # 縁の塗装はげ: 角を丸めた法線との差で縁を見つけ、むらを掛ける
    bv = new('ShaderNodeBevel', samples=8); bv.inputs['Radius'].default_value = .012; ge = new('ShaderNodeNewGeometry'); dot = new('ShaderNodeVectorMath', operation='DOT_PRODUCT'); L.new(bv.outputs[0], dot.inputs[0]); L.new(ge.outputs['Normal'], dot.inputs[1])
    ed = new('ShaderNodeMapRange'); ed.inputs[1].default_value = .985; ed.inputs[2].default_value = .9; L.new(dot.outputs['Value'], ed.inputs[0])
    nz = new('ShaderNodeMapRange'); nz.inputs[1].default_value = .44; nz.inputs[2].default_value = .56; L.new(fine.outputs['Fac'], nz.inputs[0]); mk = _math(N, L, 'MULTIPLY', ed.outputs[0], nz.outputs[0]); mk = _math(N, L, 'MULTIPLY', mk, wear)
    # くぼみの汚れ
    ao = new('ShaderNodeAmbientOcclusion', samples=4); ao.inputs['Distance'].default_value = .16; dr = new('ShaderNodeMapRange'); dr.inputs[1].default_value = .75; dr.inputs[2].default_value = .2; L.new(ao.outputs['AO'], dr.inputs[0]); dk = _math(N, L, 'MULTIPLY', dr.outputs[0], dirt)
    base = new('ShaderNodeMixRGB', blend_type='MULTIPLY'); base.inputs[0].default_value = 1; base.inputs[1].default_value = (*col, 1); rmp = new('ShaderNodeMapRange'); rmp.inputs[3].default_value = 1 - var * 2; rmp.inputs[4].default_value = 1 + var; L.new(big.outputs['Fac'], rmp.inputs[0]); at = new('ShaderNodeAttribute', attribute_name='pv'); pr = new('ShaderNodeMapRange'); pr.inputs[3].default_value = .86; pr.inputs[4].default_value = 1.06; L.new(at.outputs['Fac'], pr.inputs[0]); L.new(_math(N, L, 'MULTIPLY', rmp.outputs[0], pr.outputs[0]), base.inputs[2])
    d = new('ShaderNodeMixRGB'); L.new(dk, d.inputs[0]); L.new(base.outputs[0], d.inputs[1]); d.inputs[2].default_value = (.035, .03, .028, 1)
    e = new('ShaderNodeMixRGB'); L.new(mk, e.inputs[0]); L.new(d.outputs[0], e.inputs[1]); e.inputs[2].default_value = (*bare, 1); L.new(e.outputs[0], b.inputs['Base Color'])
    r = new('ShaderNodeMapRange'); r.inputs[3].default_value = rough - .1; r.inputs[4].default_value = rough + .16; L.new(big.outputs['Fac'], r.inputs[0]); L.new(r.outputs[0], b.inputs['Roughness'])
    mt = new('ShaderNodeMapRange'); mt.inputs[3].default_value = metal; mt.inputs[4].default_value = max(metal, .35); L.new(mk, mt.inputs[0]); L.new(mt.outputs[0], b.inputs['Metallic'])
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    return m


def _set(n, k):
    for a, v in k.items(): setattr(n, a, v)
    return n
def _math(N, L, op, a, b):
    n = N.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]
def _emit(name, col, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k; return m


# 敵の色。設定画(art/concept/pal.py)に合わせ、光の下で見て調整した値。質感ごとに (色, 粗さ, 金属感, 塗装の艶)
def _hex(s): return tuple((lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)(int(s[i:i + 2], 16) / 255) for i in (1, 3, 5))
GREEN = dict(glow=((.0, 1, .28), 2.6), hot=((.12, 1, .45), 5))
FOE = dict(
    valg=dict(white=('#3b4252', .37, .7, .2), ink=('#12141b', .42, .6, .2), accent=('#c08a2e', .28, .9, 0), grey=('#aeb4bf', .27, .9, 0), ink2=('#5b2390', .6, .0, 0), dark=('#1a1c22', .45, .7, 0), gun=('#4a505c', .35, .95, 0), steel=('#c3c9d3', .2, 1, 0), black=('#08090c', .6, .2, 0)),
    rin=dict(white=('#262a35', .34, .35, .4), ink=('#c22a14', .3, .1, .6), accent=('#dcc18a', .4, .15, .3), grey=('#cfd4dc', .2, 1, 0), ink2=('#7d150f', .38, .1, .4), dark=('#17191f', .45, .7, 0), gun=('#464c58', .35, .95, 0), steel=('#c3c9d3', .2, 1, 0), black=('#07080a', .6, .2, 0)),
    oldo=dict(white=('#857a66', .62, .05, 0), ink=('#2a2624', .5, .6, 0), accent=('#b8741c', .3, .92, 0), grey=('#c9bfa8', .55, .05, .05), ink2=('#5c5346', .6, .05, 0), dark=('#1c1a1a', .48, .7, 0), gun=('#565a60', .38, .95, 0), steel=('#b9bec6', .25, 1, 0), black=('#0a0909', .65, .2, 0)))


KIND = dict(valg=dict(white='steel', ink='steel', grey='steel', accent='metal', ink2='cloth', steel='steel'), rin=dict(white='lacquer', ink='lacquer', ink2='cloth', accent='lacquer', grey='blade'),
            oldo=dict(white='stone', grey='stone', ink2='stone', ink='steel', accent='bronze'))


def _worn(name, col, rough, metal, coat, kind):
    """敵の質感。鋼は打ち跡とこすれ傷、漆は艶と縁のすれ、石は欠けとしみ、青銅は緑の錆。模様は計算で作り、bake.py が画像に焼き付ける。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N['Principled BSDF']; new = lambda t, **k: _set(N.new(t), k)
    co = new('ShaderNodeTexCoord').outputs['Object']; geo = new('ShaderNodeNewGeometry')
    def noise(sc, det=6, st=None, dist=0.):
        n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Distortion'].default_value = dist; v = co
        if st: q = new('ShaderNodeMapping'); q.inputs['Scale'].default_value = st; q.inputs['Rotation'].default_value = (.2, .1, .35); L.new(co, q.inputs[0]); v = q.outputs[0]
        L.new(v, n.inputs['Vector']); return n.outputs['Fac']
    def ramp(x, a, b, c=0., d=1.):
        n = new('ShaderNodeMapRange'); L.new(x, n.inputs[0])
        for i, v in enumerate((a, b, c, d)): n.inputs[i + 1].default_value = v
        return n.outputs[0]
    mul = lambda a, b: _math(N, L, 'MULTIPLY', a, b); add = lambda a, b: _math(N, L, 'ADD', a, b); most = lambda a, b: _math(N, L, 'MAXIMUM', a, b)
    def mix(f, a, b, mode='MIX'):
        n = new('ShaderNodeMixRGB', blend_type=mode)
        for i, v in enumerate((f, a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v if i == 0 else (v, v, v, 1)
            elif isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    big, mid, fine = noise(1.7, 8), noise(7, 8, dist=.4), noise(30, 6); scr = noise(5, 3, (22, 1.1, 22)); scr2 = noise(5, 3, (1.4, 26, 9))
    bv = new('ShaderNodeBevel', samples=8); bv.inputs['Radius'].default_value = .02; dot = new('ShaderNodeVectorMath', operation='DOT_PRODUCT'); L.new(bv.outputs[0], dot.inputs[0]); L.new(geo.outputs['Normal'], dot.inputs[1])
    ed = ramp(dot.outputs['Value'], .992, .93); ao = new('ShaderNodeAmbientOcclusion', samples=8, only_local=True); ao.inputs['Distance'].default_value = .2; cav = ramp(ao.outputs['AO'], .8, .25)
    pv = new('ShaderNodeAttribute', attribute_name='pv').outputs['Fac']; hard = kind in ('steel', 'blade', 'metal')
    k = {'steel': (.66, .55, .18), 'metal': (.7, 1, .1), 'lacquer': (.5, .55, .06), 'cloth': (.7, .5, .1), 'stone': (.6, 1, .22), 'bronze': (.7, .9, .12), 'blade': (.08, .4, .03)}[kind]    # 汚れ、縁のはげ、色むら
    c = mix(1., col, mul(ramp(big, .3, .7, 1 - k[2], 1 + k[2] * .6), ramp(pv, 0, 1, .88, 1.08)), 'MULTIPLY')
    worn = mul(ed, ramp(add(mul(fine, .3), mul(mid, .7)), .42, .62)); marks = mul(ramp(scr, .64, .7), ramp(mid, .5, .62)); marks = most(marks, mul(ramp(scr2, .67, .72), ramp(big, .5, .6)))
    r = add(rough - .06, mul(mid, .14)); mt = metal; h = mul(fine, .1)
    if kind == 'steel': h = add(mul(mid, .55), mul(marks, -.35)); r = add(r, mul(ramp(big, .4, .65), .1)); c = mix(mul(marks, .4), c, (.4, .43, .48))
    if kind == 'blade': h = mul(scr, .12)
    if kind == 'cloth':    # 織り目
        w = new('ShaderNodeTexWave', bands_direction='DIAGONAL'); w.inputs['Scale'].default_value = 26; w.inputs['Distortion'].default_value = .6; L.new(co, w.inputs['Vector']); h = mul(w.outputs['Fac'], .5); c = mix(.35, c, ramp(w.outputs['Fac'], 0, 1, .55, 1.15), 'MULTIPLY')
    if kind == 'stone':
        vo = new('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 2.1; q = new('ShaderNodeMixRGB', blend_type='ADD'); q.inputs[0].default_value = .35; L.new(co, q.inputs[1]); nn = new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 4; L.new(co, nn.inputs['Vector']); L.new(nn.outputs['Color'], q.inputs[2]); L.new(q.outputs[0], vo.inputs['Vector'])
        crack = mul(ramp(vo.outputs['Distance'], .012, .002), ramp(big, .52, .62)); h = add(add(mul(mid, .8), mul(fine, .5)), mul(most(crack, worn), -1.2)); c = mix(ramp(mid, .42, .7, 0, .5), c, tuple(x * .55 for x in col)); c = mix(mul(crack, .85), c, (.02, .018, .015)); r = add(r, .08)
    stain = mul(ramp(noise(3, 6, (5, .7, 5)), .52, .7), k[0] * .55); c = mix(most(mul(cav, k[0]), stain), c, tuple(x * .22 + .004 for x in col)); r = add(r, mul(cav, .2))
    if kind == 'bronze': g = most(mul(cav, .9), mul(ramp(mid, .54, .66), .75)); c = mix(g, c, (.07, .22, .17)); r = add(r, mul(g, .3)); mt = ramp(g, 0, 1, metal, .1)
    bare = {'steel': (.42, .45, .5), 'metal': (.95, .72, .36), 'lacquer': (.2, .17, .16), 'cloth': tuple(min(1, x * 2 + .03) for x in col), 'stone': tuple(min(1, x * 1.55 + .03) for x in col), 'bronze': (.9, .58, .26), 'blade': (.8, .83, .88)}[kind]
    e = mul(worn, k[1]); c = mix(e, c, bare); L.new(c, B.inputs['Base Color'])
    if hard: mt = add(mul(e, 1 - metal), metal)
    if isinstance(mt, float): B.inputs['Metallic'].default_value = mt
    else: L.new(mt, B.inputs['Metallic'])
    L.new(r, B.inputs['Roughness']); bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = {'stone': .55, 'steel': .16, 'cloth': .35}.get(kind, .1); bp.inputs['Distance'].default_value = .03; L.new(h, bp.inputs['Height']); bv2 = new('ShaderNodeBevel', samples=6); bv2.inputs['Radius'].default_value = .008; L.new(bv2.outputs[0], bp.inputs['Normal']); L.new(bp.outputs[0], B.inputs['Normal'])
    B.inputs['Coat Weight'].default_value = coat; B.inputs['Coat Roughness'].default_value = .1; return m


def foe_materials(bot):
    m = {k: _worn(k, _hex(c), r, q, t, KIND[bot].get(k, 'metal' if k in ('gun', 'steel') else 'steel')) for k, (c, r, q, t) in FOE[bot].items()}
    m.update({k: _emit(k, *v) for k, v in GREEN.items()}); m['glass'] = m['black'].copy(); return m


def materials(bot='alto'):
    if bot in FOE: return foe_materials(bot)
    g = bpy.data.materials.new('glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.004, .006, .009, 1); b.inputs['Roughness'].default_value = .06; b.inputs['Coat Weight'].default_value = 1
    return dict(white=_paint('white', (.44, .455, .48), .3, wear=.3, coat=.45, dirt=.25, var=.02), grey=_paint('grey', (.26, .28, .31), .36, wear=.25, dirt=.25), ink=_paint('ink', (.017, .019, .024), .33, .15, .3, .4, bare=(.2, .21, .23), dirt=.2), ink2=_paint('ink2', (.05, .055, .065), .4, .2, .3, .2, dirt=.2), accent=_paint('accent', (.85, .16, .01), .32, wear=.3, dirt=.2),
                dark=_paint('dark', (.022, .024, .029), .42, .7, .4, 0, dirt=.3), gun=_paint('gun', (.11, .117, .13), .33, .95, .4, 0), steel=_paint('steel', (.5, .52, .55), .2, 1, .2, 0, dirt=.3), black=_paint('black', (.006, .006, .007), .6, .2, 0, 0, dirt=0),
                glow=_emit('glow', (.0, .36, 1), 3.4), hot=_emit('hot', (.02, .45, 1), 6), glass=g)


FLAT = dict(white=(.60, .62, .65, 0, .3), grey=(.26, .28, .31, 0, .4), ink=(.017, .019, .024, .15, .35), ink2=(.05, .055, .065, .2, .4), accent=(.85, .16, .01, 0, .35), dark=(.022, .024, .029, .7, .45), gun=(.11, .117, .13, .95, .35), steel=(.5, .52, .55, 1, .25), black=(.006, .006, .007, .2, .65))


def flat(mats):
    """書き出し用。計算で作った質感は渡せないので、色と金属感だけの質感に替える。"""
    for k, (r, g, b, m, q) in FLAT.items():
        n = mats[k].node_tree.nodes['Principled BSDF']; lk = mats[k].node_tree.links
        for x in ('Base Color', 'Roughness', 'Metallic'):
            for l in list(n.inputs[x].links): lk.remove(l)
        n.inputs['Base Color'].default_value = (r, g, b, 1); n.inputs['Metallic'].default_value = m; n.inputs['Roughness'].default_value = q


VIEW = {'hero': ((-3.4, 8.6, -2.3), (0, 0, .75), 40), 'face': ((-1.25, 3.1, 2.15), (0, 0, 2.25), 85), 'face2': ((-3.2, 1.1, 2.5), (0, -.15, 2.25), 85), 'front': ((-4.6, 12.0, .2), (0, 0, .62), 43), 'chest': ((-2.6, 6.8, 1.4), (0, 0, 1.0), 62), 'lower': ((-2.8, 7.0, -.6), (0, 0, -1.75), 62), 'rear': ((3.4, -8.2, 1.8), (0, 0, .4), 42), 'right': ((6.6, 10.6, .3), (0, 0, .2), 50), 'back': ((5.4, -11.4, 2.2), (0, 0, .4), 50), 'low': ((-3.2, 6.6, -2.4), (0, 0, .5), 40), 'bust': ((-2.0, 5.2, 2.0), (0, .1, 1.5), 60), 'legs': ((-2.6, 6.0, -.9), (0, 0, -1.9), 60), 'wing': ((-1.5, 7.0, 3.2), (1.8, 0, 2.6), 70), 'side': ((-10.4, .4, .6), (0, 0, .15), 52)}


STUDIO = dict(valg=((.05, .04, .085), (.62, .5, 1)), rin=((.085, .03, .026), (1, .62, .5)), oldo=((.085, .068, .046), (1, .8, .5)))    # 背景の色、ふちの光の色


def studio(bot, cam):
    """敵の紹介用の照明。大きな面の光を金属に映し込み、暗い体の輪郭を後ろの光で出す。"""
    s = bpy.context.scene; bgc, rim = STUDIO[bot]; q = Vector((cam[0], cam[1], 0)).normalized(); r = Vector((-q.y, q.x, 0)); u = Vector((0, 0, 1))
    for o in [o for o in s.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    for a, sx, sy, col, k in (((-6, 6, 6.5), 5, 5, (1, .95, .88), 1500), ((7, 6, 1.5), 3, 9, (.75, .85, 1), 420), ((-7, -4.5, 3), 1.6, 10, rim, 850), ((6.5, -5, 4), 1.6, 10, (.8, .9, 1), 650), ((0, -2, 9), 7, 3, (1, 1, 1), 500), ((0, 7, -6), 9, 5, rim, 160)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); s.collection.objects.link(l); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = sx, sy; l.data.color = col; l.data.energy = k; l.visible_camera = False
        l.location = r * a[0] + q * a[1] + u * a[2]; l.rotation_euler = (-l.location).to_track_quat('-Z', 'Z').to_euler()
    N = s.world.node_tree.nodes; e = next(n for n in N if n.type == 'VALTORGB').color_ramp.elements
    for x, k in zip(e, (.25, 1.5, .5, .16)): x.color = (*[v * k for v in bgc], 1)
    N['Background'].inputs[1].default_value = .8


def scene(view, w, h, spp, space=False):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = spp; s.cycles.use_adaptive_sampling = False; s.cycles.max_bounces = 5; s.cycles.use_denoising = True
    try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: s.cycles.use_denoising = False; print('ノイズ除去なし')
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.image_settings.color_depth = '16'; vl = s.view_layers[0]; vl.use_pass_normal = True; vl.cycles.denoising_store_passes = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .3
    pos, tgt, lens = VIEW[view]; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); s.camera = cam; cam.location = pos; cam.data.lens = lens; cam.data.clip_end = 2000; cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    f = -1 if view == 'back' or view == 'rear' else 1
    for loc, size, col, k in (((-6 * f, 6 * f, 8), 4, (1, .93, .85), 1500), ((8 * f, 3 * f, 2), 6, (.45, .68, 1), 110), ((3 * f, -8 * f, 6), 4, (.6, .8, 1), 900), ((-6 * f, -6 * f, 1), 3, (.7, .85, 1), 420), ((0, 5 * f, -7), 7, (.3, .55, 1), 120)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); bpy.context.collection.objects.link(l); l.data.size = size; l.data.color = col; l.data.energy = k; l.location = loc; l.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); l.visible_camera = False
    wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; N, L = wd.node_tree.nodes, wd.node_tree.links; bg = N['Background']; co = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(co.outputs['Generated'], sep.inputs[0]); rp = N.new('ShaderNodeValToRGB'); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; L.new(sep.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].color = (.05, .12, .26, 1); e[1].color = (.012, .014, .022, 1); e.new(.46).color = (.03, .055, .11, 1); e.new(.62).color = (.02, .025, .045, 1); L.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .55

    if space: _space(s, N, L, bg, co, pos)


def _space(s, N, L, bg, co, pos):
    """背景に星と地球を置く。"""
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 170; L.new(co.outputs['Generated'], vo.inputs['Vector']); st = N.new('ShaderNodeMapRange'); st.inputs[1].default_value = .075; st.inputs[2].default_value = .02; L.new(vo.outputs['Distance'], st.inputs[0])
    ne = N.new('ShaderNodeTexNoise'); ne.inputs['Scale'].default_value = 2.2; ne.inputs['Detail'].default_value = 9; L.new(co.outputs['Generated'], ne.inputs['Vector']); cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .42; e[0].color = (.0015, .002, .006, 1); e[1].position = .8; e[1].color = (.05, .035, .11, 1); L.new(ne.outputs['Fac'], cr.inputs[0])
    ad = N.new('ShaderNodeMixRGB'); ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1; L.new(cr.outputs[0], ad.inputs[1]); L.new(st.outputs[0], ad.inputs[2])
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixRGB'); L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); old = bg.inputs[0].links[0].from_socket; L.new(old, mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], bg.inputs[0])
    d = -Vector((pos[0], pos[1], 0)).normalized(); R = 300
    m = bpy.data.materials.new('earth'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord')
    a = N.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 3; a.inputs['Detail'].default_value = 12; a.inputs['Distortion'].default_value = .6; c = N.new('ShaderNodeTexNoise'); c.inputs['Scale'].default_value = 5.5; c.inputs['Detail'].default_value = 15; c.inputs['Roughness'].default_value = .66; c.inputs['Distortion'].default_value = .35
    for q in (a, c): L.new(tc.outputs['Object'], q.inputs['Vector']); 
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 60,) * 3; L.new(tc.outputs['Object'], mp.inputs[0]); [L.new(mp.outputs[0], q.inputs['Vector']) for q in (a, c)]
    r1 = N.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements; e[0].position = .5; e[0].color = (.006, .05, .16, 1); e[1].position = .58; e[1].color = (.07, .1, .045, 1); L.new(a.outputs['Fac'], r1.inputs[0]); r2 = N.new('ShaderNodeMapRange'); r2.inputs[1].default_value = .47; r2.inputs[2].default_value = .72; L.new(c.outputs['Fac'], r2.inputs[0])
    x = N.new('ShaderNodeMixRGB'); L.new(r2.outputs[0], x.inputs[0]); L.new(r1.outputs[0], x.inputs[1]); x.inputs[2].default_value = (.75, .8, .86, 1); L.new(x.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 7; L.new(lw.outputs['Facing'], pw.inputs[0]); b.inputs['Emission Color'].default_value = (.08, .38, 1, 1); ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 2.6; L.new(pw.outputs[0], ml.inputs[0]); L.new(ml.outputs[0], b.inputs['Emission Strength'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R, location=(d.x * 190, d.y * 190, -R + 6)); o = bpy.context.object; o.data.materials.append(m); o.visible_diffuse = o.visible_glossy = False
    for p in o.data.polygons: p.use_smooth = True
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.collection.objects.link(sun); sun.data.energy = 1.6; sun.rotation_euler = (.75, -.5, 0)


# ── 絵の下敷き。線を引くための情報(向き、奥行き、部品、質感)と、粘土色の陰影を書き出す
def passes(out, mats, names, light=(-.62, .74, .52)):
    s = bpy.context.scene; vl = s.view_layers[0]
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_material_index = vl.use_pass_object_index = True; a = vl.aovs.add(); a.name = 'pv'; a.type = 'VALUE'
    for i, n in enumerate(names):
        m = mats[n]; m.pass_index = i + 1; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        o = N.new('ShaderNodeOutputMaterial'); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.8, .8, .8, 1); L.new(d.outputs[0], o.inputs[0])
        t = N.new('ShaderNodeAttribute'); t.attribute_name = 'pv'; v = N.new('ShaderNodeOutputAOV'); v.name = 'pv'; L.new(t.outputs['Fac'], v.inputs['Value'])
    for i, o in enumerate([o for o in s.objects if o.type == 'MESH']): o.pass_index = i + 1
    for o in [o for o in s.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    k = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN')); s.collection.objects.link(k); k.data.energy = 3.2; k.data.angle = .03; k.rotation_euler = (s.camera.matrix_world.to_3x3() @ Vector(light)).to_track_quat('Z', 'Y').to_euler()
    w = bpy.data.worlds.new('clay'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55; s.world = w
    s.cycles.use_denoising = False; s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'; s.cycles.max_bounces = 2; s.cycles.diffuse_bounces = 1
    im = s.render.image_settings; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '32'; rx, ry = s.render.resolution_x, s.render.resolution_y
    s.cycles.pixel_filter_type = 'BOX'; s.cycles.filter_width = .01; s.cycles.samples = 1; s.render.filepath = out + '_line.exr'; bpy.ops.render.render(write_still=True)
    s.cycles.filter_width = 1.5; s.cycles.samples = 24; s.render.resolution_x, s.render.resolution_y = rx // 2, ry // 2; s.render.filepath = out + '_clay.exr'; bpy.ops.render.render(write_still=True)


def fit(only=None, margin=.05):
    """機体が画面いっぱいに入るよう、焦点距離と位置のずれを決める。only は入れたい部品の名前。"""
    from bpy_extras.object_utils import world_to_camera_view as wcv
    s = bpy.context.scene; c = s.camera; bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in s.objects if o.type == 'MESH' and (not only or o.name in only) for v in list(o.data.vertices)[::7]]
    for _ in range(3):
        q = [wcv(s, c, p) for p in pts]; x0, x1, y0, y1 = min(a.x for a in q), max(a.x for a in q), min(a.y for a in q), max(a.y for a in q); W, H = s.render.resolution_x, s.render.resolution_y; m = max(W, H)
        k = (1 - 2 * margin) / max(x1 - x0, y1 - y0); c.data.shift_x += ((x0 + x1) / 2 - .5) * W / m; c.data.shift_y += ((y0 + y1) / 2 - .5) * H / m; c.data.lens *= k; c.data.shift_x *= k; c.data.shift_y *= k; bpy.context.view_layer.update()
