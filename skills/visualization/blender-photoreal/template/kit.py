"""Shared Blender helpers: node shorthand, worn surfaces, bevelled parts, pipes, text, scanned props, scattering."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, noise
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
rad = math.radians; M = {}
class N:
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, inputs=None, **props):
        n = s.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def math(s, op, a, b=0., clamp=False):
        return s('ShaderNodeMath', {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def ramp(s, v, lo, hi, a=0., b=1.):
        return s('ShaderNodeMapRange', {'Value': v, 'From Min': lo, 'From Max': hi, 'To Min': a, 'To Max': b}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b):
        n = s('ShaderNodeMix', data_type='RGBA'); so = [i for i in n.inputs if i.enabled]
        for q, v in zip(so, (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, q)
            else: q.default_value = v
        return next(o for o in n.outputs if o.enabled)
    def noise(s, vec, scale, detail=4., rough=.55):
        return s('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
    def tex(s, name, key, vec):
        f = next(p for p in os.listdir(f'{A}/{name}') if p.startswith(key + '.'))
        im = bpy.data.images.load(f'{A}/{name}/{f}', check_existing=True)
        if key != 'diff': im.colorspace_settings.name = 'Non-Color'
        return s('ShaderNodeTexImage', {'Vector': vec}, image=im).outputs[0]
def new_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); n = N(m.node_tree)
    out = n('ShaderNodeOutputMaterial'); b = n('ShaderNodeBsdfPrincipled')
    m.node_tree.links.new(b.outputs[0], out.inputs[0]); return m, n, b, out
def setin(n, node, **kw):
    for k, v in kw.items():
        q = node.inputs[k.replace('_', ' ')]
        if isinstance(v, bpy.types.NodeSocket): n.t.links.new(v, q)
        else: q.default_value = v

def surf(name, col, rough, metal=0., bump=0., bscale=400., coat=0., sheen=0., var=.25, dust=0.):
    m, n, b, _ = new_mat(name); p = n('ShaderNodeTexCoord').outputs['Object']
    v = n.noise(p, 9., 6.); lo = tuple(c*(1-var) for c in col); hi = tuple(min(1, c*(1+var)) for c in col)
    setin(n, b, Base_Color=n.mix(v, (*lo, 1), (*hi, 1)), Metallic=metal, Roughness=n.ramp(v, .3, .7, max(.03, rough-.09), min(1, rough+.09)),
          Coat_Weight=coat, Coat_Roughness=.05, Sheen_Weight=sheen)
    if dust:
        q = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
        d = n.math('MULTIPLY', n.ramp(n.noise(p, 5., 9., .7), .40, .68), n.ramp(q, -.3, .9, .25, 1.)); sp = n.ramp(n.noise(p, 130., 2.), .66, .72)
        st = n('ShaderNodeVectorMath', {0: p, 1: (9, 160, 160)}, operation='MULTIPLY').outputs[0]
        d = n.math('MULTIPLY', n.math('ADD', d, n.math('ADD', n.math('MULTIPLY', sp, .7), n.math('MULTIPLY', n.ramp(n.noise(st, 1., 2.), .70, .74), .45))), dust, True)
        c0 = b.inputs['Base Color'].links[0].from_socket; setin(n, b, Base_Color=n.mix(d, c0, (.17, .145, .115, 1)))
    if bump: setin(n, b, Normal=n('ShaderNodeBump', {'Height': n.noise(p, bscale, 3.), 'Strength': bump, 'Distance': .001}).outputs[0])
    M[name] = m; return m
def glow(name, col, e):
    m, n, b, _ = new_mat(name); setin(n, b, Base_Color=(0, 0, 0, 1), Emission_Color=(*col, 1), Emission_Strength=e, Roughness=.2); M[name] = m
# ---------- geometry helpers
def link(name, data, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o); o.parent = parent
    o.location = loc; o.rotation_euler = rot
    if mat and data: data.materials.append(M[mat])
    return o
def empty(name, parent, loc, rot=(0, 0, 0)): return link(name, None, None, parent, loc, rot)
def bm_obj(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return link(name, me, mat, parent, loc, rot)
def rbox(name, loc, size, mat, parent, rot=(0, 0, 0), bev=.004):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(size)*.45), segments=3, profile=.5, affect='EDGES')
    o = bm_obj(name, bm, mat, parent, loc, rot); o.modifiers.new('wn', 'WEIGHTED_NORMAL'); return o
def cyl(name, a, b, r, mat, parent, r2=None, seg=32, bev=.0008):
    a, b = Vector(a), Vector(b); d = b-a; bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .8], offset=bev, segments=2, affect='EDGES')
    o = bm_obj(name, bm, mat, parent, (a+b)/2, d.to_track_quat('Z', 'Y').to_euler()); o.modifiers.new('wn', 'WEIGHTED_NORMAL'); return o
def pipe(name, pts, r, mat, parent, smooth=True, cyclic=False):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True; c.resolution_u = 16
    s = c.splines.new('BEZIER' if smooth else 'POLY'); P = s.bezier_points if smooth else s.points; P.add(len(pts)-1)
    for q, v in zip(P, pts):
        if smooth: q.co = v; q.handle_left_type = q.handle_right_type = 'AUTO'
        else: q.co = (*v, 1)
    s.use_cyclic_u = cyclic; return link(name, c, mat, parent)
def text(s, loc, size, mat, parent, align='CENTER'):
    c = bpy.data.curves.new('txt', 'FONT'); c.body = s; c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.extrude = .0001; return link('txt', c, mat, parent, loc)
# ---------- worn and photo-based materials
def painted(name, col):
    """enclosure paint that has lived: chipped edges, streaks, boot scuffs low down, greasy handling marks, dust on ledges"""
    m, n, b, _ = new_mat(name); g = n('ShaderNodeNewGeometry').outputs; pos, nrm = g['Position'], g['Normal']; z = n('ShaderNodeSeparateXYZ', {0: pos}).outputs[2]
    rnd = n('ShaderNodeObjectInfo').outputs['Random']; tone = n.math('ADD', .94, n.math('MULTIPLY', rnd, .12))
    base = n('ShaderNodeHueSaturation', {'Color': (*col, 1), 'Value': tone}).outputs[0]
    bev = n('ShaderNodeBevel', {'Radius': .0035}, samples=6).outputs[0]; edge = n.ramp(n('ShaderNodeVectorMath', {0: bev, 1: nrm}, operation='DOT_PRODUCT').outputs['Value'], .985, .90)
    chip = n.math('MULTIPLY', edge, n.ramp(n.noise(pos, 26., 7., .7), .54, .62))
    sv = n('ShaderNodeVectorMath', {0: pos, 1: (34., 34., 1.3)}, operation='MULTIPLY').outputs[0]; streak = n.math('MULTIPLY', n.ramp(n.noise(sv, 1., 5.), .56, .78), .30)
    hv = n('ShaderNodeVectorMath', {0: pos, 1: (5., 5., 75.)}, operation='MULTIPLY').outputs[0]; scuff = n.math('MULTIPLY', n.ramp(n.noise(hv, 1., 4., .65), .60, .66), n.ramp(z, .75, .12))
    blot = n.math('MULTIPLY', n.ramp(n.noise(pos, 2.6, 9., .72), .48, .74), .26); up = n('ShaderNodeSeparateXYZ', {0: nrm}).outputs[2]
    dust = n.math('MULTIPLY', n.ramp(up, .5, .95), n.ramp(n.noise(pos, 7., 7.), .25, .65, .45, .85)); low = n.math('MULTIPLY', n.ramp(z, .55, .08), .30)
    c = n.mix(n.math('ADD', n.math('ADD', streak, blot), low, True), base, (.135, .120, .095, 1)); c = n.mix(n.math('MULTIPLY', scuff, .75), c, (.03, .03, .03, 1)); c = n.mix(dust, c, (.36, .33, .28, 1)); c = n.mix(chip, c, (.40, .40, .39, 1))
    smear = n.ramp(n.noise(pos, 5.5, 8., .7), .35, .7, .30, .58)
    dent = n.noise(pos, 3.2, 2.); h = n.math('ADD', n.math('MULTIPLY', n.noise(pos, 240., 2.), .05), dent)
    setin(n, b, Base_Color=c, Roughness=n.math('ADD', smear, n.math('MULTIPLY', dust, .3), True), Metallic=n.math('MULTIPLY', chip, .8), Normal=n('ShaderNodeBump', {'Height': h, 'Strength': .22, 'Distance': .006}).outputs[0]); M[name] = m
def photo_mat(name, tex, size, value=1., sat=1., rough=1., bump=1., paint=None, axis='xy', shine=None):
    m, n, b, _ = new_mat(name); s = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs[0]}).outputs
    v = n('ShaderNodeCombineXYZ', {0: n.math('DIVIDE', s['XYZ'.index(axis[0].upper())], size), 1: n.math('DIVIDE', s['XYZ'.index(axis[1].upper())], size)}).outputs[0]
    col = n('ShaderNodeHueSaturation', {'Color': n.tex(tex, 'diff', v), 'Value': value, 'Saturation': sat}).outputs[0]
    if paint: col = n.mix(paint[3], col, (*paint[:3], 1))
    r = n.math('MULTIPLY', n.tex(tex, 'rough', v), rough, True)
    if shine:      # sealed floor: patchy gloss and scuffs
        p = n('ShaderNodeNewGeometry').outputs[0]; r = n.math('ADD', n.math('MULTIPLY', r, .30), n.ramp(n.noise(p, 1.1, 8., .65), .35, .7, shine, shine+.20))
    setin(n, b, Base_Color=col, Roughness=r, Normal=n('ShaderNodeNormalMap', {'Color': n.tex(tex, 'nor', v), 'Strength': bump}).outputs[0]); M[name] = m
# ---------- placement, scanned assets, scattering
def plane(name, vs, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [(0, 1, 2, 3)]); return link(name, me, mat, None)
def face(origin, facing, name='face'):
    """empty whose local X = viewer's right, Y = up, Z = out of the wall"""
    z = Vector({'+x': (1, 0, 0), '-x': (-1, 0, 0), '-y': (0, -1, 0), '+y': (0, 1, 0)}[facing]); y = Vector((0, 0, 1)); x = y.cross(z)
    return empty(name, None, origin, Matrix((x, y, z)).transposed().to_euler())
def prop(asset, loc, rz):
    with bpy.data.libraries.load(f'{A}/{asset}/{asset}.blend', link=False) as (src, dst): dst.objects = src.objects
    e = empty(asset, None, loc, (0, 0, rz))
    for o in dst.objects:
        if o.type in ('MESH', 'EMPTY') and not o.name.lower().startswith(('wdg', 'wgt')):
            bpy.context.scene.collection.objects.link(o)
            if not o.parent: o.parent = e
    bpy.context.view_layer.update(); print('PROP', asset, [o.name for o in dst.objects if o.type == 'MESH' and o.name in bpy.context.scene.objects]); return e
def load(asset, names, label=None, tint=None, only=None):
    """scanned variants into a hidden collection for scatter(); tint=(hue, sat, value), only=material-name prefix to tint"""
    with bpy.data.libraries.load(f'{A}/{asset}/{asset}.blend', link=False) as (src, dst):
        missing = set(names) - set(src.objects); assert not missing, missing
        dst.objects = list(names)
    col = bpy.data.collections.new(label or asset)
    for i, o in enumerate(dst.objects):
        o.name = f'{label or asset}_{i:02d}'; col.objects.link(o)
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.node_tree: continue
            if tint:
                if not m.get('tinted'): m = m.copy(); m['tinted'] = 1; sl.material = m
                else: continue
                nt = m.node_tree
                if only and not m.name.startswith(only): continue
                for t in [x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image and 'diff' in x.image.name]:
                    to = [l.to_socket for l in t.outputs[0].links]
                    h = N(nt)('ShaderNodeHueSaturation', {'Color': t.outputs[0], 'Hue': tint[0], 'Saturation': tint[1], 'Value': tint[2]})
                    for q in to: nt.links.new(h.outputs[0], q)
                    print('TINT', m.name, len(to))
    return col
def scatter(name, col, pts, rot, scl, idx):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [])
    for k, typ, dat, f in (('rot', 'FLOAT_VECTOR', rot, 'vector'), ('scl', 'FLOAT', scl, 'value'), ('idx', 'INT', idx, 'value')):
        me.attributes.new(k, typ, 'POINT').data.foreach_set(f, np.asarray(dat).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); n = N(g)
    for d in ('INPUT', 'OUTPUT'): g.interface.new_socket('Geometry', in_out=d, socket_type='NodeSocketGeometry')
    at = lambda k, t: next(q for q in n('GeometryNodeInputNamedAttribute', {'Name': k}, data_type=t).outputs if q.enabled)
    ci = n('GeometryNodeCollectionInfo', {'Collection': col, 'Separate Children': True, 'Reset Children': True})
    ip = n('GeometryNodeInstanceOnPoints', {'Points': n('NodeGroupInput').outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True,
           'Instance Index': at('idx', 'INT'), 'Rotation': at('rot', 'FLOAT_VECTOR'), 'Scale': at('scl', 'FLOAT')})
    n('NodeGroupOutput', {0: ip.outputs[0]}); o.modifiers.new('gn', 'NODES').node_group = g
    return o
