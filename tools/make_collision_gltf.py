# 2026-11-30: rebuild the legacy teepee collision (convex wall panels with a door gap) as small glTF collision meshes.
# Stage 1 imported the visible meshes with complex-as-simple collision, so the closed door flap became a wall.
# Output: collision/<rel>_COL.gltf (Unreal x,y,z cm -> glTF x,z,y m, the same mapping UModel used). Both windings written.
import json, glob, os, re, struct, base64, itertools
PROJ = '/mnt/moddrive/projects/EarlyGameTeePees'
def hull_tris(pts):
    tris = []
    for i, j, k in itertools.combinations(range(len(pts)), 3):
        a, b, c = pts[i], pts[j], pts[k]
        u = [b[n] - a[n] for n in range(3)]; v = [c[n] - a[n] for n in range(3)]
        nrm = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        L = sum(x*x for x in nrm) ** 0.5
        if L < 1e-6: continue
        d = [sum(nrm[n]*(p[n]-a[n]) for n in range(3)) / L for p in pts]
        if all(x <= 0.05 for x in d) or all(x >= -0.05 for x in d): tris.append((i, j, k))
    return tris
out = []
for f in sorted(glob.glob(PROJ + '/json/**/SM_*.json', recursive=True)):
    j = json.load(open(f))
    bs = [x for x in j['exports'] if x.get('class', '').endswith("BodySetup'")]
    if not bs: continue
    agg = [p for p in bs[0].get('props') or [] if p['name'] == 'AggGeom']
    if not agg: continue
    hulls = [it for el in agg[0]['value'] if el['name'] == 'ConvexElems' for it in el['value']['items']]
    if not hulls or not re.match(r'SM_(Small|Med|Large)_TeePee', os.path.basename(f)): continue
    verts, idx = [], []
    for h in hulls:
        pts = [q for q in h if q['name'] == 'VertexData'][0]['value']['items']
        base = len(verts); verts += pts
        for t in hull_tris(pts): idx += [base + t[0], base + t[1], base + t[2], base + t[0], base + t[2], base + t[1]]
    pos = [(x / 100, z / 100, y / 100) for x, y, z in verts]
    pb = b''.join(struct.pack('<3f', *p) for p in pos); ib = b''.join(struct.pack('<I', i) for i in idx)
    mn = [min(p[n] for p in pos) for n in range(3)]; mx = [max(p[n] for p in pos) for n in range(3)]
    rel = os.path.relpath(f, PROJ + '/json')[:-5]
    name = rel.split('/')[-1] + '_COL'
    g = {'asset': {'version': '2.0', 'generator': 'teepee make_collision_gltf'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
         'nodes': [{'name': name, 'mesh': 0}],
         'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1, 'material': 0}]}],
         'materials': [{'name': 'M_Collision'}],
         'buffers': [{'byteLength': len(pb) + len(ib), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(pb + ib).decode()}],
         'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(pb), 'target': 34962},
                         {'buffer': 0, 'byteOffset': len(pb), 'byteLength': len(ib), 'target': 34963}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(pos), 'type': 'VEC3', 'min': mn, 'max': mx},
                       {'bufferView': 1, 'componentType': 5125, 'count': len(idx), 'type': 'SCALAR'}]}
    dst = f'{PROJ}/collision/{rel}_COL.gltf'; os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(g, open(dst, 'w'))
    out.append((rel, len(hulls), len(idx) // 3))
for r in out: print('wrote', r)
