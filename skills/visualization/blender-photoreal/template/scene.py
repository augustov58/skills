"""Starter scene: replace everything between the markers. X across, Y into the scene, Z up, metres.
blender -b --factory-startup -P scene.py -- [--scale 50] [--samples 64] [--cam hero] [--out name] [--exposure 0]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from studio import *
from route import *
a = start(); rng = np.random.default_rng(3)
# ================= scene
W, L, H = 4., 5., 3.
photo_mat('floor', 'concrete_floor_worn_001', 3.2, 1.4, .5, 1., .6); photo_mat('wall', 'brushed_concrete_03', 3., 1., .3, 1., .5, (.60, .60, .58, .5), 'xz')
painted('paint', (.17, .20, .23)); surf('emt', (.68, .69, .70), .24, 1., var=.02); surf('steel', (.55, .55, .55), .28, 1., var=.08); surf('ink', (.01, .01, .01), .6); surf('label', (.8, .8, .78), .45); glow('lens', (1., .96, .9), 30.)
plane('floor', [(0, 0, 0), (W, 0, 0), (W, L, 0), (0, L, 0)], 'floor'); plane('back', [(0, L, 0), (W, L, 0), (W, L, H), (0, L, H)], 'wall')
p = face((1.6, L-.002, 1.3), '-y'); rbox('cab', (0, 0, .10), (.6, .9, .20), 'paint', p); rbox('door', (0, 0, .205), (.55, .85, .012), 'paint', p, bev=.003); rbox('tag', (0, .30, .212), (.16, .05, .002), 'label', p, bev=.0005); text('LP-1', (0, .30, .2132), .03, 'ink', p)
solid((1.3, L-.21, .85), (1.9, L, 1.75), 'cabinet')
for x in (1.45, 1.6, 1.75): conduit([(x, L-.10, 1.75), (x, L-.10, 2.6+(1.6-x)*.8), (W, L-.10, 2.6+(1.6-x)*.8)], .027, tag=f'run {x}')
rbox('light', (2., 2.8, 2.9), (.12, 2., .04), 'lens', None); clashes()
world(strength=.3)
CAMS = dict(hero=((2.9, .8, 1.6), (1.7, L, 1.4), 28))
KEYS = [(1, (2.9, .8, 1.6), (1.7, L, 1.4)), (48, (2.3, 2.4, 1.5), (1.6, L, 1.4))]
# ================= end scene
finish(a, CAMS, KEYS)
