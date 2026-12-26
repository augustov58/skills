"""Camera look: soft bloom, slight edge colour fringing, vignette, grain. python3 grade.py in.png out.png [seed] [indoor|outdoor]"""
import sys, numpy as np
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
# contrast, vignette, shadow tint, grain
CON, VIG, TINT, GRAIN = {'indoor': (.12, .14, (0., .001, .003), .006), 'outdoor': (.34, .26, (-.006, .002, .010), .010)}[sys.argv[4] if len(sys.argv) > 4 else 'indoor']
a = np.asarray(im, 'f')/255
def scale(ch, k):
    w, h = round(W*k), round(H*k); z = Image.fromarray(ch).resize((w, h), Image.BICUBIC); l, t = (w-W)//2, (h-H)//2; return np.asarray(z.crop((l, t, l+W, t+H)))
a = np.stack([scale(a[..., 0], 1.0014), a[..., 1], a[..., 2]], 2)
hi = Image.fromarray((np.clip((a-.62)/.38, 0, 1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(W/90)); a = 1-(1-a)*(1-np.asarray(hi, 'f')/255*.16)
a = np.clip(a, 0, 1); a = a*1.05 + CON*(a*a*(3-2*a)-a)   # a little more contrast
y, x = np.mgrid[-1:1:H*1j, -1:1:W*1j]; a *= (1-VIG*np.clip((x*x+y*y*.8)/1.8, 0, 1)**1.3)[..., None]
l = a.mean(2, keepdims=True); a = a + np.array([[TINT]])*(1-l)      # cool shadows
g = np.random.default_rng(seed).normal(0, 1, (H, W)).astype('f'); g = (g*2 + np.roll(g, 1, 0) + np.roll(g, 1, 1))/2.45   # slightly soft grain
a += (g*GRAIN*(1-.5*l[..., 0]))[..., None]; Image.fromarray((np.clip(a, 0, 1)*255+.5).astype('u1')).save(sys.argv[2])
