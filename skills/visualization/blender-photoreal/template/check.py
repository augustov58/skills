"""Check a finished video and save a contact sheet beside it. python3 check.py video.mp4 [expected frames]
It measures frame count, dark frames, flicker, sudden jumps and frozen frames. It cannot tell whether the picture is good: look at the sheet."""
import subprocess, sys, numpy as np
from PIL import Image
v = sys.argv[1]; W, H = 320, 180
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, 'u1').reshape(-1, H, W, 3); g = a.mean(3); n = len(a); bad = []
b = g.mean((1, 2)); jump = np.abs(np.diff(b)); mo = np.abs(np.diff(g, axis=0)).mean((1, 2))
med = np.array([np.median(mo[max(0, i-4):i+5]) for i in range(len(mo))]); spike = mo/np.maximum(med, .3)
if len(sys.argv) > 2 and n != int(sys.argv[2]): bad.append(f'{n} frames, expected {sys.argv[2]}')
if b.min() < 8: bad.append(f'dark frame {b.argmin()+1}')
if jump.max() > 6: bad.append(f'brightness jumps {jump.max():.1f} at frame {jump.argmax()+2}')
if spike.max() > 2: bad.append(f'motion spike x{spike.max():.1f} at frame {spike.argmax()+2}')
if mo.min() < .02: bad.append(f'frozen at frame {mo.argmin()+2}')
print(f'{n} frames  brightness {b.min():.1f}-{b.max():.1f}  max jump {jump.max():.2f}  max motion spike x{spike.max():.2f}')
k = np.linspace(0, n-1, 12).round().astype(int); s = Image.new('RGB', (W*4, H*3))
for i, f in enumerate(k): s.paste(Image.fromarray(a[f]), (i % 4*W, i//4*H))
out = v.rsplit('.', 1)[0]+'_sheet.png'; s.save(out); print('sheet', out); print('PROBLEMS: '+'; '.join(bad) if bad else 'OK'); sys.exit(bool(bad))
