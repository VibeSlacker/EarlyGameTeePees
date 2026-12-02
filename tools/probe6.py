# Read-only 2026-11-30 (probe 6, saves nothing): (1) BP_BAC_Storage graphs - how does it find the inventory / what does
# it cast its owner to; (2) can import_text write the legacy convex hulls into a shell's simple collision.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary

def node_title(n):
    for fn in ('get_node_title', 'k2_get_node_title', 'get_title'):
        try: return str(getattr(n, fn)())
        except Exception: pass
    return ''

def legacy_hulls(rel):
    j = json.load(open(f'{PROJ}/json/{rel}.json'))
    bs = [x for x in j['exports'] if x.get('class', '').endswith("BodySetup'")][0]
    agg = [p for p in bs['props'] if p['name'] == 'AggGeom'][0]
    hulls = [it for el in agg['value'] if el['name'] == 'ConvexElems' for it in el['value']['items']]
    return [[q for q in h if q['name'] == 'VertexData'][0]['value']['items'] for h in hulls]

def stage(log):
    bp = unreal.load_asset('/Game/Systems/Building/BuildingActorComponents/BP_BAC_Storage')
    log('BAC_Storage parent', unreal.get_default_object(bp.generated_class()).get_class().get_super_class().get_name() if hasattr(unreal.get_default_object(bp.generated_class()).get_class(), 'get_super_class') else '?')
    names = set()
    for gname in ('EventGraph',) + tuple(str(x) for x in []):
        pass
    graphs = []
    for attr in ('ubergraph_pages', 'function_graphs'):
        try: graphs += list(bp.get_editor_property(attr))
        except Exception as ex: log.warn('graphs attr', attr, str(ex)[:80])
    if not graphs:
        for gn in ('EventGraph',):
            g = BEL.find_graph(bp, gn)
            if g: graphs.append(g)
    log('graphs', [g.get_name() for g in graphs])
    for g in graphs:
        ge = unreal.BlueprintGraphEditor.get_graph_editor(g)
        for n in ge.list_all_nodes():
            t = node_title(n); c = n.get_class().get_name()
            if c in ('K2Node_Knot', 'K2Node_VariableGet', 'K2Node_Self'): continue
            log('  ', g.get_name(), c, t)
    cdo = unreal.get_default_object(bp.generated_class())
    v = {}
    for a in dir(cdo):
        if a.startswith('_'): continue
        try: x = cdo.get_editor_property(a)
        except Exception: continue
        if callable(x): continue
        v[a] = str(x)[:80]
    log('BAC_Storage cdo props', v)
    for p, var in (('/Game/Systems/Building/Placeables/BP_PL_Chest_Medium', 'BP_BAC_Storage'), (MOD + '/BP_PL_Small_TeePee_BR_01', 'BP_BAC_Storage')):
        b = unreal.load_asset(p)
        for h in SDS.k2_gather_subobject_data_for_blueprint(b):
            d = SD.get_data(h)
            if str(SD.get_variable_name(d)) == var:
                o = SD.get_object_for_blueprint(d, b); diff = {}
                for a in v:
                    try:
                        x = str(o.get_editor_property(a))[:80]
                        if x != v[a]: diff[a] = x
                    except Exception: pass
                log('BAC_Storage template vs cdo', p.split('/')[-1], diff)
    # ---- convex via import_text (not saved)
    rel = 'Small/SM_Small_TeePee_01'
    m = unreal.load_asset(f'{MOD}/{rel}')
    bs = m.get_editor_property('body_setup'); ag = bs.get_editor_property('agg_geom')
    hulls = legacy_hulls(rel); elems = []
    for h in hulls:
        e = unreal.KConvexElem()
        txt = '(VertexData=(' + ','.join(f'(X={x},Y={y},Z={z})' for x, y, z in h) + '))'
        ok = e.import_text(txt)
        elems.append(e)
        log('import_text', ok, 'export', e.export_text()[:200])
    ag.set_editor_property('convex_elems', elems)
    bs.set_editor_property('agg_geom', ag)
    bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    ce = m.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
    log('after', len(ce), [c.export_text()[:120] for c in ce][:2])
run('probe6', stage)
