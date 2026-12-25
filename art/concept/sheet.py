"""設定画を1枚にまとめる。使い方: python art/concept/sheet.py 出力先のフォルダ [機体 ...]"""
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ni
import ink
from pal import PAL, NAMES

HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(HERE, '..', 'robot', 'build.py')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'   # fonts-noto-cjk
BOT = dict(   # 名前、役割、説明、帯の色、主な角度、顔の角度
    dorga=('A', 'ドルガ', '重装型　大柄・力・殴り合い', ['ひざまで届く巨大な腕と、', '肩まで跳ね上がる装甲。', '前腕の杭が、打撃の瞬間に', '前へ出る。'], '#ff6a1a', '-3.4,6.2,-1.7,.1,.2,.2,30', '-2.2,5,1.2,0,.4,1.9,60'),
    rapina=('B', 'ラピナ', '高速型　細身・剣士', ['すべての板が、燕のように', '後ろへ流れる。', '3節の長い脚で跳び、', '尾で釣り合いを取る。'], '#ff3d6e', '-7,5,-.6,0,0,.2,40', '-4.2,3.4,2.0,0,.2,1.9,60'),
    alto=('主', 'アルト', '万能型　剣と銃・主役機', ['白い外装のすき間から、', '黒い骨組みが見える。', '顔は、黒い面に', '細い光が1本だけ。'], '#1fa3e0', '-4.4,8.6,-2.0,0,0,.4,38', '-2.6,5,1.4,0,.1,2.2,60'),
    cano=('C', 'カノープス', '砲撃型　長距離・索敵', ['4本の脚で体を支え、', '長い砲を2門同時に撃つ。', '背中の輪が、遠くの敵を', '見つける。'], '#1d8f86', '-5.6,9.0,-1.6,0,-.2,.9,36', '-2.6,5,1.4,0,.1,1.8,60'),
    # 敵。最後の3つは、壊れた後の角度、壊す部位、その説明
    valg=('1', 'ヴァルグ', '第1階層　黒い鋼の騎士', ['体に合わない右腕だけで、', '鉄板のような大剣を', '引きずって迫る。', '一振りは重いが遅い。'], '#7a57d6', '-4.6,8.4,-1.4,0,0,.2,40', '-2.4,5,1.0,0,.2,1.7,60', '-3.0,8.4,-1.0,0,0,.2,40', '右腕を壊すと', '大剣を落とし、素手で飛び込んでくる'),
    rin=('3', 'リン', '第3階層　双剣の旅人', ['顔は、深い笠の影の中。', '袖と裾を布のように流し、', '波打つ2本の刃で', '続けざまに斬る。'], '#e8452c', '4.4,8.4,-1.6,0,0,.2,40', '2.6,5,.6,0,.2,1.6,60', '4.2,8.4,-1.2,0,0,.2,40', '左腕を壊すと', '剣が1本になり、連撃が短くなる'),
    oldo=('5', 'オルド', '第5階層　要塞の門番', ['体より大きい門を盾にして、', '正面からの攻撃を通さない。', '鍵の形の長柄で突く。', '鍵穴から核の光がもれる。'], '#d08a2a', '4.0,8.8,-1.0,0,0,.2,40', '2.2,5,1.2,0,.2,1.7,60', '4.2,8.4,-1.0,0,0,.2,40', '盾を壊すと', '重い殻が外れ、身軽な本体が出る'))


def shot(out, name, bot, size, cam, fit, margin, pose='ready'):
    b = os.path.join(out, name)
    if '--keep' in sys.argv and os.path.exists(b + '_clay.exr'): return b
    subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', BUILD, '--', b, '--robot', bot, '--pose', pose, '--size', '%dx%d' % size, '--cam', cam, '--fit', fit, '--margin', str(margin), '--passes'], check=True, stdout=subprocess.DEVNULL); return b


def band(im, col, x0, y0, x1, y1, seed):
    """絵の後ろに置く、筆で引いたような色の帯。"""
    h, w = im.shape[:2]; yy, xx = np.mgrid[:h, :w].astype(np.float32); d = np.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / d, (y1 - y0) / d; u = ((xx - x0) * ux + (yy - y0) * uy) / d; v = (xx - x0) * -uy + (yy - y0) * ux
    st = ni.zoom(np.random.default_rng(seed).normal(size=(200, 6)), (4, 2), order=1); f = ni.map_coordinates(st, [np.clip(v + 400, 0, 799), np.clip(u * 11, 0, 11)], order=1)
    a = np.clip((150 + 16 * ink.noise(h, w, 70, seed) - np.abs(v)) / 8, 0, 1) * np.clip((u + .03 * f) * 26, 0, 1) * np.clip((1 - u + .06 * f) * 14, 0, 1) * np.clip(.86 + .14 * f, .35, 1); return im * (1 - a[..., None] * .92) + ink.hexc(col) * a[..., None] * .92


def sheet(out, bot):
    no, name, role, text, col, cam, face, *br = BOT[bot]; c = [float(v) for v in cam.split(',')]; back = ','.join(map(str, [-c[0] * .9, -c[1], 1.6, *c[3:]]))
    jobs = [(bot + '_a', (1500, 1500), cam, 'all', .03), (bot + '_f', (700, 640), face, 'head', .36 if br and bot != 'rin' else .2), (bot + '_b', (820, 690), br[0], 'all', .03, 'broken') if br else (bot + '_b', (700, 760), back, 'all', .03)]
    with ThreadPoolExecutor(2) as ex: A, F, B = ex.map(lambda j: shot(out, j[0], bot, *j[1:]), jobs)
    a, f, b = (ink.draw(q, PAL[bot], NAMES, i + 1, k=k) for i, (q, k) in enumerate(((A, 1.0), (F, 1.8), (B, 1.05))))
    H, W = 1560, 2720; im = ink.paper(H, W); im = band(im, col, 330, 1420, 1920, 250, 3); im = ink.over(im, a, 460 if br else 400, 30)
    im[60:700, 1970:2670] = np.array(ink.hexc(col)) * .10 + im[60:700, 1970:2670] * .90; im = ink.over(im, f, 1970, 60); im = ink.over(im, b, 1880 if br else 1970, 850 if br else 770)
    p = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)); s = Image.fromarray((a[1] * 255).astype(np.uint8)).resize((300, 300), Image.LANCZOS); d = ImageDraw.Draw(p); T = lambda x, y, t, z, w='Regular', c='#14151c': d.text((x, y), t, font=ImageFont.truetype(FONT % w, z), fill=c)
    T(60, 50 if no < 'Z' else 60, no, 150 if no < 'Z' else 120, 'Bold', col); T(200, 62, name, 84, 'Bold'); T(204, 170, role, 34, 'Regular', '#4b505e')
    for i, t in enumerate(text): T(72, 270 + i * 44, t, 28, 'Regular', '#4b505e')
    if br: d.rectangle((1970, 736, 1978, 836), fill=col); T(1998, 726, br[1], 38, 'Bold'); T(1998, 786, br[2], 30, 'Regular', '#4b505e')
    p.paste('#14151c', (80, 520), s); p.save(os.path.join(out, bot + '_sheet.png')); return p


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    for n in [a for a in sys.argv[2:] if a[0] != '-'] or BOT: sheet(out, n)
