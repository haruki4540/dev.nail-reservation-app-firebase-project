"""描いた画像の仕上げ。ざらつきを取り、光る所をにじませる。使い方: python art/robot/finish.py 画像.png [...]  → 同じ名前の .jpg。必要なもの: numpy, scipy, Pillow, oidn"""
import sys
import numpy as np, oidn
from PIL import Image
from scipy import ndimage as ni


def clean(a):
    a = np.ascontiguousarray(a); o = np.zeros_like(a); h, w = a.shape[:2]; d = oidn.NewDevice(); oidn.CommitDevice(d); f = oidn.NewFilter(d, 'RT')
    oidn.SetSharedFilterImage(f, 'color', a, oidn.FORMAT_FLOAT3, w, h); oidn.SetSharedFilterImage(f, 'output', o, oidn.FORMAT_FLOAT3, w, h); oidn.CommitFilter(f); oidn.ExecuteFilter(f); return o


def bloom(a):
    g = np.clip(a[..., 1] - np.maximum(a[..., 0], .55 * a[..., 1]) + .0, 0, 1)[..., None] * a + np.clip(a.min(2) - .93, 0, 1)[..., None] * 3 * a; k = a.shape[0] / 1000
    return 1 - (1 - np.clip(a, 0, 1)) * np.prod([1 - np.clip(ni.gaussian_filter(g, (s * k, s * k, 0)) * w, 0, 1) for s, w in ((6, .5), (22, .6), (60, .5))], 0)


for f in sys.argv[1:]:
    a = np.asarray(Image.open(f).convert('RGB'), dtype=np.float32) / 255; Image.fromarray((np.clip(bloom(clean(a)), 0, 1) * 255 + .5).astype(np.uint8)).save(f.rsplit('.', 1)[0] + '.jpg', quality=92)
