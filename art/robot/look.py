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


def materials():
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
