# Test 2026-12-01 on a scratch copy: make a real override of ClientGetCraftingGUICenterPanel returning 'ChestInventory'.
# add_function_graph auto-renames to _0 (name taken by the native parent). Try: point the entry node's FunctionReference
# at the native declaring class + rename the graph, rebuild result node, set ReturnValue, compile, call on a spawned actor.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary; GE = unreal.BlueprintGraphEditor
FN = 'ClientGetCraftingGUICenterPanel'
SCR = MOD + '/_scratch/BP_OverrideTest'

def call_panel(log, label, cls):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(cls, unreal.Vector(9000, 9000, 0))
    r = None
    for args in ((None,), ()):
        try: r = a.call_method(FN, args); log('CALL', label, repr(r)); break
        except Exception as ex: log.warn('call', label, args, str(ex)[:160])
    eas.destroy_actor(a); return r

def stage(log):
    log('override-ish names', [n for n in dir(unreal) if 'override' in n.lower()][:30])
    for c in ('PlaceableBase', 'InteractableInterface', 'BuildableBase', 'Actor'):
        k = getattr(unreal, c, None)
        log('declares?', c, k is not None and hasattr(k, 'client_get_crafting_gui_center_panel'))
    call_panel(log, 'vanilla container', unreal.load_asset('/Game/Systems/Building/Placeables/BP_PlaceableItemContainer').generated_class())
    if EAL.does_asset_exist(SCR): EAL.delete_asset(SCR)
    bp = EAL.duplicate_asset(MOD + '/BP_TeePee_ShelterBase_Bedroll', SCR)
    g = BEL.add_function_graph(bp, 'TmpPanelFn')
    ge = GE.get_graph_editor(g)
    entry = [n for n in ge.list_all_nodes() if n.get_class().get_name() == 'K2Node_FunctionEntry'][0]
    fr = entry.get_editor_property('function_reference')
    log('entry function_reference before', fr.export_text())
    for parent in ('/Script/ConanSandbox.PlaceableBase', '/Script/ConanSandbox.InteractableInterface'):
        ok = fr.import_text(f'(MemberParent="/Script/CoreUObject.Class\'{parent}\'",MemberName="{FN}")')
        log('import_text', parent, ok, fr.export_text())
        k = getattr(unreal, parent.split('.')[-1], None)
        if k is not None and hasattr(k, 'client_get_crafting_gui_center_panel'): break
    entry.set_editor_property('function_reference', fr)
    try: g.rename(FN); log('graph renamed', g.get_name())
    except Exception as ex: log.warn('graph rename', str(ex)[:200])
    BEL.compile_blueprint(bp)
    g = BEL.find_graph(bp, FN); log('find_graph after', g.get_name() if g else None)
    ge = GE.get_graph_editor(g) if g else ge
    for n in ge.list_all_nodes():
        log('node', n.get_class().get_name(), [f'{p.get_pin_name()}:{p.get_pin_type_display_string()}' for p in n.list_all_pins()])
    res = [n for n in ge.list_all_nodes() if n.get_class().get_name() == 'K2Node_FunctionResult']
    res = res[0] if res else ge.add_return_node()
    log('result pins', [f'{p.get_pin_name()}:{p.get_pin_type_display_string()}' for p in res.list_all_pins()])
    entry = [n for n in ge.list_all_nodes() if n.get_class().get_name() == 'K2Node_FunctionEntry'][0]
    try:
        thenp = entry.find_then_pin(); execp = res.find_execute_pin()
        log('connect', thenp.try_create_connection(execp))
    except Exception as ex: log.warn('connect', str(ex)[:200])
    try:
        rv = res.find_input_pin('ReturnValue'); log('set ReturnValue', rv.set_pin_value('ChestInventory'), rv.get_pin_value())
    except Exception as ex: log.warn('ReturnValue', str(ex)[:200])
    ok = BEL.compile_blueprint(bp); log('compiled', ok)
    log('errors', [str(n.error_msg)[:120] for n in ge.list_nodes_with_errors()] if hasattr(ge, 'list_nodes_with_errors') else '')
    call_panel(log, 'scratch after', bp.generated_class())
run('test_override2', stage)
