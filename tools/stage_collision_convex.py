# 2026-11-30 fix round 3: give every teepee shell the legacy SIMPLE convex collision (wall panels + top cap, door gap left
# open), like vanilla tents. Round 2 used the same hulls only as complex (per-triangle) collision; in game the camera
# still passed through the walls. VertexData is protected in Python, so each KConvexElem is filled with import_text.
# Setting collision_trace_flag after agg_geom fires BodySetup PostEditChange -> physics data rebuilt with a new GUID.
# The _COL complex collision mesh stays assigned (same hulls) for complex queries.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
import re

def legacy_hulls(rel):
    j = json.load(open(f'{PROJ}/json/{rel}.json'))
    bs = [x for x in j['exports'] if x.get('class', '').endswith("BodySetup'")][0]
    agg = [p for p in bs['props'] if p['name'] == 'AggGeom'][0]
    hulls = [it for el in agg['value'] if el['name'] == 'ConvexElems' for it in el['value']['items']]
    return [[q for q in h if q['name'] == 'VertexData'][0]['value']['items'] for h in hulls]

def stage(log):
    rels = []
    for r, _, fs in os.walk(PROJ + '/json'):
        for f in fs:
            if f.endswith('.json') and re.match(r'SM_(Small|Med|Large)_TeePee', f):
                rels.append(os.path.relpath(os.path.join(r, f), PROJ + '/json').replace('\\', '/')[:-5])
    done = 0
    for rel in sorted(rels):
        hulls = legacy_hulls(rel)
        if not hulls: log.warn('no legacy hulls', rel); continue
        m = unreal.load_asset(f'{MOD}/{rel}')
        if not m: log.err('shell mesh missing', rel); continue
        elems = []
        for h in hulls:
            e = unreal.KConvexElem()
            if not e.import_text('(VertexData=(' + ','.join(f'(X={x},Y={y},Z={z})' for x, y, z in h) + '))'):
                log.err('import_text failed', rel); break
            elems.append(e)
        else:
            bs = m.get_editor_property('body_setup'); ag = bs.get_editor_property('agg_geom')
            ag.set_editor_property('convex_elems', elems)
            for k in ('box_elems', 'sphere_elems', 'sphyl_elems'): ag.set_editor_property(k, [])
            bs.set_editor_property('agg_geom', ag)
            bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
            bs = m.get_editor_property('body_setup')
            n = len(bs.get_editor_property('agg_geom').get_editor_property('convex_elems'))
            ok = n == len(hulls) and bs.get_editor_property('collision_trace_flag') == unreal.CollisionTraceFlag.CTF_USE_DEFAULT
            EAL.save_loaded_asset(m)
            (log if ok else log.err)('convex collision', rel, 'hulls', n, '/', len(hulls), 'ctf', bs.get_editor_property('collision_trace_flag'),
                                    'ccm', (m.get_editor_property('complex_collision_mesh') or m).get_name())
            done += ok
    (log if done == len(rels) else log.err)('convex shells done', done, '/', len(rels))
run('stage_collision_convex', stage)
