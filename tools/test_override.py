# Test 2026-12-01 on a scratch copy (deleted after): override ClientGetCraftingGUICenterPanel -> 'ChestInventory'
# (what BP_PlaceableItemContainer does; our teepees return None, so the storage GUI has no centre panel).
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary
FN = 'ClientGetCraftingGUICenterPanel'
SCR = MOD + '/_scratch/BP_OverrideTest'

def call_panel(log, label, cls):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(cls, unreal.Vector(9000, 9000, 0))
    try: log('CALL', label, a.call_method(FN))
    except Exception as ex: log.warn('call', label, str(ex)[:200])
    eas.destroy_actor(a)

def stage(log):
    GE = unreal.BlueprintGraphEditor
    for m in ('create_and_edit_function_graph', 'add_return_node', 'add_graph_output_parameter', 'get_graph_editor_by_name', 'create_node_from_name'):
        log('DOC', m, (getattr(GE, m).__doc__ or '')[:600].replace('\n', ' | '))
    for m in ('add_function_graph', 'find_graph', 'add_override_function'):
        if hasattr(BEL, m): log('BELDOC', m, (getattr(BEL, m).__doc__ or '')[:400].replace('\n', ' | '))
    call_panel(log, 'vanilla container', unreal.load_asset('/Game/Systems/Building/Placeables/BP_PlaceableItemContainer').generated_class())
    if EAL.does_asset_exist(SCR): EAL.delete_asset(SCR)
    bp = EAL.duplicate_asset(MOD + '/BP_TeePee_ShelterBase_Bedroll', SCR)
    call_panel(log, 'scratch before', bp.generated_class())
    g = None
    try:
        g = BEL.add_function_graph(bp, FN); log('add_function_graph ->', g.get_name() if g else None)
    except Exception as ex: log.warn('add_function_graph', str(ex)[:200])
    if g is None:
        try:
            ge = GE.create_and_edit_function_graph(bp, FN); g = ge.get_graph() if ge else None
            log('create_and_edit_function_graph ->', g.get_name() if g else None)
        except Exception as ex: log.warn('create_and_edit_function_graph', str(ex)[:200])
    if g:
        ge = GE.get_graph_editor(g)
        for n in ge.list_all_nodes():
            log('node', n.get_class().get_name(), n.get_node_title(), [str(p)[:100] for p in n.list_all_pins()])
            for p in n.list_all_pins():
                log('   pin attrs', [a for a in dir(p) if not a.startswith('_')][:80]); break
    BEL.compile_blueprint(bp)
    call_panel(log, 'scratch after', bp.generated_class())
run('test_override', stage)
