"""敵をゲーム用のGLBにする。計算で作った質感を画像に焼き付け、動きも入れる。
使い方: blender -b --factory-startup -P art/robot/bake.py -- 出力.glb --robot valg|rin|oldo [--tex 2048] [--spp 12] [--keep 画像を置くフォルダ]
--keep を付けると、焼き付けた画像を残し、次からはそれを使う。動きだけを直す時に速い。形か質感を変えたら、フォルダの中の画像を消してから作り直す。
できるもの: 部品ごとに分かれた形(壊す部位を個別に消せる)、画像3枚(色、影と粗さと金属感、凹凸)、動き idle / attack / broken。
軸は試作と同じ(上が+Y、前が-Z、右が+X)。2つ目のUVには揺れの値を入れる。u が揺れの強さ(根元0、先1)、v が帯ごとのずれ。"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, look, rig

av = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(av[0]); opt = lambda k, d: av[av.index(k) + 1] if k in av else d
who = opt('--robot', 'valg'); size = int(opt('--tex', '2048')); FPS = 30; bot = __import__(who); kit.Part.lite = True; t0 = time.time(); say = lambda *a: print(who, *a, round(time.time() - t0, 1), '秒', flush=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
mats = look.materials(who); OB = {}
for n, p, two in bot.parts():
    if two == 1:
        items = [[b.copy(), *r] for b, *r in p.items]; OB[n + 'R'] = p.build(mats); q = kit.Part(n + 'L'); q.items = items; OB[n + 'L'] = q.build(mats, True)
    else: OB[n] = p.build(mats, two == -1)
root = bpy.data.objects.new(who, None); sc = bpy.context.scene; sc.collection.objects.link(root)
for n, o in OB.items(): o.name = o.data.name = n; o.parent = root; o.rotation_mode = 'QUATERNION'
say('組み立て', sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in OB.values()), '三角形')

# ── UV。全部品で1枚の画像を分け合う。光る面は画像を使わないので小さくする
for o in OB.values():
    o.data.uv_layers.new(name='UVMap'); o.select_set(True)
bpy.context.view_layer.objects.active = next(iter(OB.values()))
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin_method='FRACTION', margin=.0012, rotate=True); bpy.ops.object.mode_set(mode='OBJECT'); say('UV')

# ── 焼き付け。部品どうしの影が入らないよう、離して並べた写しを1つにまとめて使う(部品ごとに焼くより、ずっと速い)
bpy.ops.object.select_all(action='DESELECT'); cp = []
for i, o in enumerate(OB.values()):
    c = o.copy(); c.data = o.data.copy(); c.parent = None; sc.collection.objects.link(c); c.data.transform(kit.T(i % 5 * 14, 0, i // 5 * 14)); c.matrix_basis = kit.T(); c.select_set(True); cp.append(c); o.hide_render = True
bpy.context.view_layer.objects.active = cp[0]; bpy.ops.object.join()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt('--spp', '12')); sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'
used = [mats[k] for k in kit.MATS if k not in ('glow', 'hot', 'glass')]; IM = {}


def bake(name, kind, wire=None, srgb=False):
    keep = opt('--keep', ''); png = os.path.abspath(os.path.join(keep, f'{who}_{name}.png')) if keep else ''
    if png and os.path.exists(png): im = IM[name] = bpy.data.images.load(png); im.name = f'{who}_{name}'; im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return
    im = IM[name] = bpy.data.images.new(f'{who}_{name}', size, size, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; undo = []
    for m in set(mats.values()):
        N, L = m.node_tree.nodes, m.node_tree.links; t = N.new('ShaderNodeTexImage'); t.image = im; N.active = t; undo.append((m, [t], None))
        if wire and m in used:
            b = N['Principled BSDF']; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); e = N.new('ShaderNodeEmission'); new = wire(N, L, b, e); L.new(e.outputs[0], o.inputs[0]); undo[-1] = (m, [t, e, *new], (b, o))
    bpy.ops.object.bake(type=kind)
    for m, ns, w in undo:
        for n in ns: m.node_tree.nodes.remove(n)
        if w: m.node_tree.links.new(w[0].outputs[0], w[1].inputs[0])
    if png: os.makedirs(keep, exist_ok=True); im.filepath_raw = png; im.file_format = 'PNG'; im.save()
    say('焼き付け', name)


def src(L, sock, to):
    if sock.links: L.new(sock.links[0].from_socket, to)
    else: to.default_value = sock.default_value


def w_color(N, L, b, e): src(L, b.inputs['Base Color'], e.inputs[0]); return []
def w_orm(N, L, b, e):
    c = N.new('ShaderNodeCombineColor'); a = N.new('ShaderNodeAmbientOcclusion'); a.samples = 12; a.only_local = True; a.inputs['Distance'].default_value = .35
    L.new(a.outputs['AO'], c.inputs[0]); src(L, b.inputs['Roughness'], c.inputs[1]); src(L, b.inputs['Metallic'], c.inputs[2]); L.new(c.outputs[0], e.inputs[0]); return [c, a]


bake('color', 'EMIT', w_color, True); bake('orm', 'EMIT', w_orm); bake('normal', 'NORMAL')
for im in IM.values(): im.pack()
bpy.data.objects.remove(cp[0])
for o in OB.values(): o.hide_render = False

# ── 質感を2つにまとめる。body は画像を貼った面、core は緑に光る面
body = bpy.data.materials.new(who + '_body'); body.use_nodes = body.use_backface_culling = True; N, L = body.node_tree.nodes, body.node_tree.links; b = N['Principled BSDF']; tx = {}
for k, im in IM.items(): tx[k] = N.new('ShaderNodeTexImage'); tx[k].image = im
sep = N.new('ShaderNodeSeparateColor'); nm = N.new('ShaderNodeNormalMap'); L.new(tx['color'].outputs[0], b.inputs['Base Color']); L.new(tx['orm'].outputs[0], sep.inputs[0]); L.new(sep.outputs[1], b.inputs['Roughness']); L.new(sep.outputs[2], b.inputs['Metallic']); L.new(tx['normal'].outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); gn = N.new('ShaderNodeGroup'); gn.node_tree = g; L.new(sep.outputs[0], gn.inputs[0])
glow = look._emit(who + '_core', (.02, 1, .3), 1.5); lit = {kit.MATS.index('glow'), kit.MATS.index('hot')}
for o in OB.values():
    me = o.data; mi = [int(p.material_index in lit) for p in me.polygons]; me.materials.clear(); me.materials.append(body)
    if any(mi): me.materials.append(glow)
    for p, i in zip(me.polygons, mi): p.material_index = i
    s, q = me.attributes['sway'].data, me.attributes['phase'].data
    if any(v.value > 0 for v in s):
        u = me.uv_layers.new(name='sway').data
        for l in me.loops: u[l.index].uv = (s[l.vertex_index].value, q[l.vertex_index].value)
    for k in ('sway', 'phase', 'pv'):
        a = me.attributes.get(k)
        if a and a.data_type == 'FLOAT': me.attributes.remove(a)

# ── 動き。部品ごとに1コマずつ位置と向きを入れる
sc.render.fps = FPS
for name, (dur, pose, breath, keys) in bot.MOVE.items():
    base = {**rig.IDLE, **{**rig.POSE, **bot.POSE}[pose]}; n = round(dur * FPS); acts = {}; last = {}
    R0 = rig.solve(bot.DIM, base); R1 = dict(R0); bot.attach(R1, pose); drop = {k: v for k, v in R1.items() if k.startswith(('blade', 'door')) and R0.get(k) is not v}
    for f in range(n + 1):
        t = f / FPS; W = rig.solve(bot.DIM, rig.pose_at(base, keys, t, breath, dur)); bot.attach(W, pose)
        if pose == 'broken': W.update(drop)    # 落ちた武器や門は、息づかいで動かさない
        for k, o in OB.items():
            l, r, _ = W[k].decompose()
            if k in last and last[k].dot(r) < 0: r.negate()
            last[k] = r.copy()
            if k not in acts: acts[k] = bpy.data.actions.new(f'{name}_{k}'); acts[k]['c'] = 0; CU = [acts[k].fcurves.new('location', index=i) for i in range(3)] + [acts[k].fcurves.new('rotation_quaternion', index=i) for i in range(4)]; [c.keyframe_points.add(n + 1) for c in CU]
            for c, v in zip(acts[k].fcurves, (*l, *r)): p = c.keyframe_points[f]; p.co = (f, v); p.interpolation = 'LINEAR'
    for k, o in OB.items():
        a = o.animation_data or o.animation_data_create(); tr = a.nla_tracks.new(); tr.name = name; s = tr.strips.new(name, 0, acts[k]); tr.mute = False
W = rig.solve(bot.DIM, {**rig.IDLE, **bot.POSE['ready']}); bot.attach(W, 'ready')
for k, o in OB.items(): o.matrix_basis = W[k]
say('動き')
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=False, export_animation_mode='NLA_TRACKS', export_image_format='JPEG', export_jpeg_quality=88, export_optimize_animation_size=True, export_optimize_animation_keep_anim_object=True, export_tangents=False)
say('書き出し', round(os.path.getsize(out) / 1e6, 1), 'MB')
