# Inspect Enhanced shelter/bedroll classes and try duplicate+reparent in memory (nothing saved).
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
PL = '/Game/Systems/Building/Placeables/'
def comps(bp):
    out = []
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SD.get_data(h); o = SD.get_object_for_blueprint(d, bp)
        out.append(f"{SD.get_variable_name(d)}:{o.get_class().get_name() if o else '?'}{'(inh)' if SD.is_inherited_component(d) else ''}")
    return out
def chain(cls):
    out = []
    while cls:
        out.append(cls.get_name())
        try: cls = unreal.SystemLibrary.get_super_class(cls) if hasattr(unreal.SystemLibrary,'get_super_class') else None
        except Exception: break
    return out
def graphs(bp):
    out = {}
    for gname in ['EventGraph', 'UserConstructionScript', 'Player Enters', 'Player Leaves', 'ApplyBuff', 'RemoveBuff', 'Hazard Tick']:
        g = BEL.find_graph(bp, gname)
        if g:
            ge = unreal.BlueprintGraphEditor.get_graph_editor(g)
            out[gname] = [n.get_class().get_name().replace('K2Node_', '') + ':' + n.get_name()[:40] for n in ge.list_all_nodes()][:40]
    return out
def stage(log):
    for n in ['BP_PL_SurvivalistTent', 'BP_PL_Bedroll_Clean', 'BP_PL_RespawnPoint', 'BP_PL_SecondaryRespawnPoint', 'BP_Master_Placeables']:
      try:
        bp = unreal.load_asset(PL + n)
        if not bp: log.err('missing', n); continue
        cls = bp.generated_class()
        log('==', n, 'chain', chain(cls))
        log('   comps', comps(bp))
        g = graphs(bp)
        for k, v in g.items(): log('   graph', k, len(v), v)
        cdo = unreal.get_default_object(cls)
        log('   props', [a for a in dir(cdo) if any(s in a.lower() for s in ('shelter','buff','hazard','container','lock','stack','respawn','bed','energy','trigger'))][:40])
      except Exception as ex: log.err('section', n, ex)
    tent = PL + 'BP_PL_SurvivalistTent'
    for par in ['BP_PL_Bedroll_Clean', 'BP_PL_RespawnPoint']:
      try:
        dst = f'{MOD}/_probe/Shelter_{par}'
        if EAL.does_asset_exist(dst): EAL.delete_asset(dst)
        d = EAL.duplicate_asset(tent, dst)
        if not d: log.err('duplicate failed', par); continue
        BEL.reparent_blueprint(d, EAL.load_blueprint_class(PL + par))
        ok = BEL.compile_blueprint(d)
        errs = []
        for gname in ['EventGraph'] + list(graphs(d).keys()):
            g = BEL.find_graph(d, gname)
            if g: errs += [n.get_name() for n in unreal.BlueprintGraphEditor.get_graph_editor(g).list_nodes_with_errors()]
        log('reparent copy of SurvivalistTent onto', par, 'compiled', ok, 'error nodes', errs[:20], 'comps', comps(d))
      except Exception as ex: log.err('reparent', par, ex)
run('probe_shelter', stage)
