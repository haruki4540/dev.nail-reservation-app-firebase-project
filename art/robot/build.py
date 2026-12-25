"""使い方: blender -b --factory-startup -P art/robot/build.py -- 出力先 [--robot alto|dorga|rapina|cano|valg|rin|oldo] [--pose 構え] [--view 見る向き] [--size 幅x高さ] [--spp 数] [--cam x,y,z,tx,ty,tz,焦点距離] [--hide 部品名,部品名] [--fit all|部品名 --margin 余白] [--passes] [--space] [--lite] [--glb 書き出すファイル]"""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, look, rig
from kit import RX

av = sys.argv[sys.argv.index('--') + 1:]; out = av[0]
opt = lambda k, d: av[av.index(k) + 1] if k in av else d
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
who = opt('--robot', 'alto'); bot = __import__(who); kit.Part.lite = '--lite' in av; t0 = time.time(); mats = look.materials(who); OB = {}
pose = opt('--pose', 'ready'); hide = opt('--hide', '').split(',') + (getattr(bot, 'BROKEN', []) if pose == 'broken' else [])    # broken は部位が壊れた後の姿
for n, p, two in bot.parts():
    if n in hide: continue
    if two == 1:
        items = [[b.copy(), *r] for b, *r in p.items]; OB[n + 'R'] = p.build(mats); q = kit.Part(n + 'L'); q.items = items; OB[n + 'L'] = q.build(mats, True)
    else: OB[n] = p.build(mats, two == -1)
for n in hide:
    if n in OB: bpy.data.objects.remove(OB.pop(n))
root = bpy.data.objects.new('root', None); bpy.context.collection.objects.link(root); root.matrix_world = RX(math.pi / 2)
tri = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in OB.values()); print('三角形', tri, '組み立て', round(time.time() - t0, 1), '秒')

# ── 構え
W = rig.solve(getattr(bot, 'DIM', {}), {**rig.IDLE, **{**rig.POSE, **getattr(bot, 'POSE', {})}[pose]})
if hasattr(bot, 'attach'): bot.attach(W, pose)
for n, o in OB.items(): o.name = n; o.parent = root; o.matrix_basis = W[n]

if '--glb' in av:
    look.flat(mats); bpy.ops.export_scene.gltf(filepath=opt('--glb', ''), export_format='GLB', export_apply=True)
if '--cam' in av:
    c = [float(x) for x in opt('--cam', '').split(',')]; look.VIEW['cam'] = (c[:3], c[3:6], c[6])
W_, H_ = map(int, opt('--size', '720x900').split('x')); look.scene('cam' if '--cam' in av else opt('--view', 'front'), W_, H_, int(opt('--spp', '32')), '--space' in av)
if who in look.STUDIO and '--space' not in av and '--passes' not in av: look.studio(who, bpy.context.scene.camera.location)
if '--fit' in av: look.fit(None if opt('--fit', '') == 'all' else opt('--fit', '').split(','), float(opt('--margin', '.05')))
if '--passes' in av:
    look.passes(os.path.abspath(out), mats, kit.MATS); sys.exit()
bpy.context.scene.render.filepath = os.path.abspath(out); t0 = time.time(); bpy.ops.render.render(write_still=True); print('描画', round(time.time() - t0, 1), '秒', out)
