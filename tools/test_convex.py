# Test 2026-11-30 (saves nothing): can Python write the legacy convex hulls straight into a shell's simple collision?
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *

def legacy_hulls(rel):
    j = json.load(open(f'{PROJ}/json/{rel}.json'))
    bs = [x for x in j['exports'] if x.get('class', '').endswith("BodySetup'")][0]
    agg = [p for p in bs['props'] if p['name'] == 'AggGeom'][0]
    hulls = [it for el in agg['value'] if el['name'] == 'ConvexElems' for it in el['value']['items']]
    return [[q for q in h if q['name'] == 'VertexData'][0]['value']['items'] for h in hulls]

def stage(log):
    rel = 'Small/SM_Small_TeePee_01'
    m = unreal.load_asset(f'{MOD}/{rel}')
    bs = m.get_editor_property('body_setup')
    ag = bs.get_editor_property('agg_geom')
    log('before convex', len(ag.get_editor_property('convex_elems')), 'boxes', len(ag.get_editor_property('box_elems')),
        'ctf', bs.get_editor_property('collision_trace_flag'))
    e = unreal.KConvexElem()
    log('KConvexElem attrs', [a for a in dir(e) if not a.startswith('_')])
    hulls = legacy_hulls(rel); log('legacy hulls', len(hulls), [len(h) for h in hulls])
    elems = []
    for h in hulls:
        e = unreal.KConvexElem()
        for pn in ('vertex_data', 'VertexData'):
            try: e.set_editor_property(pn, [unreal.Vector(*p) for p in h]); break
            except Exception as ex: log.warn('set', pn, str(ex)[:120])
        elems.append(e)
    try:
        ag.set_editor_property('convex_elems', elems)
        ag.set_editor_property('box_elems', []); ag.set_editor_property('sphere_elems', []); ag.set_editor_property('sphyl_elems', [])
        bs.set_editor_property('agg_geom', ag)
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    except Exception as ex: log.err('write agg', ex)
    ag2 = m.get_editor_property('body_setup').get_editor_property('agg_geom')
    ce = ag2.get_editor_property('convex_elems')
    try: vd = [len(c.get_editor_property('vertex_data')) for c in ce]
    except Exception as ex: vd = 'n/a ' + str(ex)[:80]
    log('after convex', len(ce), 'verts', vd)
    try:
        sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        log('subsystem collision count', sme.get_simple_collision_count(m), 'convex', sme.get_convex_collision_count(m))
        log('sme methods', [a for a in dir(sme) if 'collision' in a.lower() or 'convex' in a.lower()])
    except Exception as ex: log.warn('sme', ex)
run('test_convex', stage)
