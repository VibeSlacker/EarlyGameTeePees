# Read-only: what does Enhanced's container class have that the bedroll/respawn classes lack? (storage design, 2026-11-30)
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
BEL = unreal.BlueprintEditorLibrary
PL = '/Game/Systems/Building/Placeables/'
NAMES = ['BP_PlaceableItemContainer', 'BP_PL_Chest_Medium', 'BP_PL_Bedroll_Clean', 'BP_PL_RespawnPoint', 'BP_PL_Icebox']
def supers(cls):
    out = []
    for _ in range(12):
        if cls is None: break
        out.append(cls.get_name())
        nxt = None
        for fn in ('get_super_class', 'get_super_struct'):
            try: nxt = getattr(cls, fn)(); break
            except Exception: pass
        cls = nxt
    return out
def stage(log):
    attrs = {}
    for n in NAMES:
        try:
            bp = unreal.load_asset(PL + n)
            if not bp: log.err('missing', n); continue
            cls = bp.generated_class(); cdo = unreal.get_default_object(cls)
            log('=====', n, 'cdo class', type(cdo).__name__, 'supers', supers(cls))
            try: log('   parent_class', bp.get_editor_property('parent_class'))
            except Exception as ex: log('   parent_class n/a', str(ex)[:80])
            for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
                d = SD.get_data(h); o = SD.get_object_for_blueprint(d, bp)
                log('   comp', str(SD.get_variable_name(d)), o.get_class().get_name() if o else '?', 'inh' if SD.is_inherited_component(d) else 'own')
            a = set(x for x in dir(cdo) if not x.startswith('_')); attrs[n] = a
            for g in ('EventGraph', 'UserConstructionScript'):
                gr = BEL.find_graph(bp, g)
                if gr:
                    nodes = unreal.BlueprintGraphEditor.get_graph_editor(gr).list_all_nodes()
                    log('   graph', g, len(nodes), [x.get_name()[:40] for x in nodes][:60])
        except Exception:
            import traceback; log.err('section', n, traceback.format_exc())
    if 'BP_PL_Chest_Medium' in attrs and 'BP_PL_Bedroll_Clean' in attrs:
        log('chest-only attrs', sorted(attrs['BP_PL_Chest_Medium'] - attrs['BP_PL_Bedroll_Clean']))
        log('bedroll-only attrs', sorted(attrs['BP_PL_Bedroll_Clean'] - attrs['BP_PL_Chest_Medium']))
    if 'BP_PL_RespawnPoint' in attrs and 'BP_PL_Bedroll_Clean' in attrs:
        log('respawn-only attrs', sorted(attrs['BP_PL_RespawnPoint'] - attrs['BP_PL_Bedroll_Clean']))
    sp = EAL.load_blueprint_class('/Game/Systems/Building/BuildingActorComponents/BP_BAC_SpawnPoints')
    if sp:
        c = unreal.get_default_object(sp)
        log('BAC_SpawnPoints attrs', sorted(x for x in dir(c) if not x.startswith('_') and not x.startswith('get_') and not x.startswith('set_'))[:200])
run('probe_storage', stage)
