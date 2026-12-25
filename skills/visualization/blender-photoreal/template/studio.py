"""Command line, Cycles setup, camera, walk-through path and render loop shared by every scene."""
import argparse, json, os, sys, time
from kit import *
ROOT = os.path.dirname(os.path.abspath(__file__)); T0 = time.time()

def start():
    """parse arguments after '--' and empty the scene; call first"""
    ap = argparse.ArgumentParser()
    ap.add_argument('--cam', default=None, help='still camera name'); ap.add_argument('--out', help='still file name, no extension')
    ap.add_argument('--fly', type=int, nargs=3, metavar=('START', 'END', 'STEP')); ap.add_argument('--fly-dir', default='renders/fly')
    ap.add_argument('--scale', type=int, default=50); ap.add_argument('--samples', type=int, default=64); ap.add_argument('--exposure', type=float, default=0.)
    ap.add_argument('--border', type=float, nargs=4, metavar=('X0', 'Y0', 'X1', 'Y1'), help='render only this part, 0-1')
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []); bpy.ops.wm.read_factory_settings(use_empty=True); return a

def world(color=(.8, .9, 1.), strength=.05, hdri=None, fog=0., box=((-150, -60, -12), (150, 500, 45))):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w
    if not w.node_tree: w.use_nodes = True
    w.node_tree.nodes.clear(); n = N(w.node_tree); c = (*color, 1)
    if hdri: c = n('ShaderNodeTexEnvironment', image=bpy.data.images.load(f'{A}/{hdri}/{hdri}.exr')).outputs[0]
    n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: c, 1: strength}).outputs[0]})
    if fog:
        m = bpy.data.materials.new('fog')
        if not m.node_tree: m.use_nodes = True
        m.node_tree.nodes.clear(); k = N(m.node_tree); M['fog'] = m
        k('ShaderNodeOutputMaterial', {'Volume': k('ShaderNodeVolumeScatter', {'Color': (.9, .95, 1, 1), 'Density': fog, 'Anisotropy': .35}).outputs[0]})
        lo, hi = Vector(box[0]), Vector(box[1]); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=hi-lo, verts=bm.verts); bm_obj('fog', bm, 'fog', None, (lo+hi)/2, smooth=False)

def _setup(a):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.fps = 1920, 1080, 24; r.resolution_percentage = a.scale
    pr = bpy.context.preferences
    if 'cycles' not in pr.addons: bpy.ops.preferences.addon_enable(module='cycles')
    cp = pr.addons['cycles'].preferences; cp.compute_device_type = 'OPTIX'; cp.get_devices()
    for d in cp.devices: d.use = d.type == 'OPTIX'
    if not any(d.use for d in cp.devices): sys.exit('ERROR: no OptiX GPU found')
    c = sc.cycles; c.device = 'GPU'; c.samples = a.samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 12; c.diffuse_bounces = 6; c.transparent_max_bounces = 24; c.volume_bounces = 1; c.sample_clamp_indirect = 8
    v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = a.exposure
    if a.border: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = a.border
def _render(path):
    t = time.time(); os.makedirs(os.path.dirname(path), exist_ok=True); bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True); print(f'RENDERED {time.time()-t:.1f}s {path}', flush=True)

def path(keys, last, ease=47):
    """keys (frame, position, target) -> smoothed position and target per frame, 0..last+1; ease = smoothing window in frames"""
    F = np.arange(-ease, last+2+ease); w = np.hanning(ease); w /= w.sum(); out = []
    for col in (1, 2):
        v = np.array([k[col] for k in keys], float); q = np.stack([np.interp(F, [k[0] for k in keys], v[:, i]) for i in range(3)], 1)
        out.append(np.stack([np.convolve(np.pad(q[:, i], ease//2, 'edge'), w, 'valid') for i in range(3)], 1)[ease:])
    return out
def turn_rates(keys, last):
    """camera pan speed, degrees per second at 24 fps, one value per frame"""
    p, t = path(keys, last); d = t-p; d /= np.linalg.norm(d, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1)))*24

def finish(a, cams, keys=None, fstop=5.6, shake=1., max_turn=45.):
    """cams: name -> (position, target, lens mm); keys: walk-through [(frame, position, target)], first cam's lens"""
    sc = bpy.context.scene; name = a.cam or next(iter(cams)); loc, tgt, lens = cams[name]
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc; d = Vector(tgt)-Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', rad(.5*shake))
    cd.lens = lens; cd.clip_start = .02; cd.clip_end = 2000; cd.dof.use_dof = True; cd.dof.focus_distance = d.length; cd.dof.aperture_fstop = fstop
    _setup(a); r = sc.render; print(f'BUILT {time.time()-T0:.1f}s, {len(sc.objects)} objects', flush=True)
    if keys:
        last = keys[-1][0]; tr = turn_rates(keys, last); f = int(tr.argmax())
        print(f'TURN peak {tr.max():.0f} deg/s at frame {f}' + (f'  WARNING: over {max_turn:.0f}, labels will smear; give this move more frames' if tr.max() > max_turn else ''), flush=True)
    if not a.fly:
        bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/scene.blend'); _render(f'{ROOT}/renders/{a.out or name}.png'); return
    if not keys: sys.exit('ERROR: --fly needs keys')
    if a.fly[1] > last: sys.exit(f'ERROR: walk-through ends at frame {last}')
    P, Q = path(keys, last); nz = lambda f, s, k: noise.noise(Vector((f*s, k, .5)))
    for f in range(last+2):
        p, t = Vector(P[f]), Vector(Q[f]); q = (t-p).to_track_quat('-Z', 'Y') @ Matrix.Rotation(nz(f, .03, 13)*.010*shake, 3, 'Z').to_quaternion()
        cam.location = p + Vector((nz(f, .045, 1), nz(f, .04, 5), nz(f, .06, 9)))*.018*shake; cam.rotation_euler = q.to_euler('XYZ', cam.rotation_euler); cd.dof.focus_distance = (t-p).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f)
    cd.dof.aperture_fstop = max(fstop, 8); r.use_motion_blur = True; r.motion_blur_shutter = .4; r.use_persistent_data = True
    for f in range(a.fly[0], a.fly[1]+1, a.fly[2]): sc.frame_set(f); _render(f'{ROOT}/{a.fly_dir}/raw_{f:04d}.png')
