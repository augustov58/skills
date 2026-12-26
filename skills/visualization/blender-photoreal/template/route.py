"""Conduit and pipe runs with factory bends, plus the clash check. Needs materials emt and steel in kit.M."""
from kit import *
def arcpath(pts, r):
    """polyline with factory-bend radius corners"""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for q, c, s in zip(P, P[1:], P[2:]):
        u, v = (q-c).normalized(), (s-c).normalized(); ang = u.angle(v); d = r/math.tan(ang/2); a0, a1 = c+u*d, c+v*d
        ctr = c + (u+v).normalized()*(r/math.sin(ang/2)); e0, e1 = a0-ctr, a1-ctr; tot = e0.angle(e1); ax = e0.cross(e1).normalized()
        out += [ctr + Matrix.Rotation(tot*i/12, 3, ax) @ e0 for i in range(13)]
    return out + [P[-1]]
def conduit(pts, d=.053, mat='emt', bend=None, conn=(True, True), tag='emt'):
    """EMT run with set-screw couplings every 10 ft and connectors at the ends"""
    path = arcpath(pts, bend or d*5.5) if len(pts) > 2 else [Vector(p) for p in pts]; o = pipe('emt', path, d/2, mat, None, smooth=False); o.data.bevel_resolution = 8
    for q in o.data.splines: q.use_smooth = True
    keep(path, d/2, tag); P = [Vector(p) for p in pts]
    for i, (p, q) in enumerate(zip(P, P[1:])):
        ln = (q-p).length; u = (q-p).normalized(); s = 1.45
        while s < ln-.5: ring(p+u*s, u, d); s += 3.05
    for on, p, q in ((conn[0], P[0], P[1]), (conn[1], P[-1], P[-2])):
        if on: u = (q-p).normalized(); cyl('conn', p, p+u*.045, d*.60, 'steel', None, seg=24); cyl('lock', p, p+u*.010, d*.74, 'steel', None, seg=8)
def ring(c, u, d):
    cyl('cpl', c-u*.045, c+u*.045, d*.575, 'steel', None, seg=24); side = u.orthogonal().normalized()
    for k in (-.026, .026): cyl('ss', c+u*k+side*d*.5, c+u*k+side*(d*.5+.010), .005, 'steel', None, seg=6)
# ---------- routing register: every raceway is checked against every other and against the equipment
RUNS, BOXES = [], []
def keep(pts, rad_, tag): RUNS.append((np.array([tuple(p) for p in pts], float), rad_, tag))
def solid(lo, hi, tag): BOXES.append((np.array(lo, float), np.array(hi, float), tag))
def clashes():
    S = []
    for P, r_, t in RUNS:
        q = np.concatenate([a_ + (b_-a_)*np.linspace(0, 1, max(2, int(np.linalg.norm(b_-a_)/.015)+1))[:, None] for a_, b_ in zip(P, P[1:])]); S.append((q, r_, t, P[0], P[-1]))
    bad = []
    for i in range(len(S)):
        q, r_, t, a0, a1 = S[i]
        for lo, hi, bt in BOXES:       # ends may enter equipment they serve; anything else is a hit
            core = q[(np.linalg.norm(q-a0, axis=1) > .10) & (np.linalg.norm(q-a1, axis=1) > .10)]
            if len(core) and np.any(np.all((core > lo-r_) & (core < hi+r_), axis=1)): bad.append((t, bt))
        for j in range(i+1, len(S)):
            q2, r2, t2, b0, b1 = S[j]
            if np.any(q.min(0)-r_-r2 > q2.max(0)) or np.any(q2.min(0)-r_-r2 > q.max(0)): continue
            d = np.linalg.norm(q[:, None]-q2[None], axis=2); k = np.unravel_index(d.argmin(), d.shape)
            if d[k] < r_+r2+.004:
                pt = q[k[0]]; joined = any(np.linalg.norm(e-f) < .02 and np.linalg.norm(pt-e) < .12 for e in (a0, a1) for f in (b0, b1))
                if not joined: bad.append((t, t2, [round(float(v), 2) for v in pt]))
    print(f'CLASH CHECK: {len(RUNS)} runs, {len(BOXES)} solids, {len(bad)} clashes'); [print('  CLASH', *b_) for b_ in bad[:25]]; return bad
