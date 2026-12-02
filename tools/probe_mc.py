# Bisect the ModController save crash: build scratch controllers step by step, log before each save.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary; PIN = unreal.BlueprintGraphPinLibrary; DFL = unreal.DataTableFunctionLibrary
P = MOD + '/_probe'
def stage(log):
    vanilla = unreal.load_asset('/Game/UI/Data/DataTables/DT_ConstructionSubClassData')
    mine = unreal.load_asset(MOD + '/Teepee_SubclassTable')
    def mk(name, step):
        path = f'{P}/{name}'
        if EAL.does_asset_exist(path): EAL.delete_asset(path)
        bp = BEL.create_blueprint_asset_with_parent(path, unreal.ModController)
        graphs = [g.get_name() for g in (bp.get_editor_property('function_graphs') if True else [])] if False else None
        g = BEL.find_graph(bp, 'ModDataTableOperations')
        log(name, 'graph pre-existing', g is not None)
        if step >= 1 and g is None: g = BEL.add_function_override(bp, 'ModDataTableOperations')
        if step >= 1:
            ge = unreal.BlueprintGraphEditor.get_graph_editor(g)
            log(name, 'nodes', [n.get_class().get_name() for n in ge.list_all_nodes()])
        if step >= 2:
            node = ge.add_call_function_node('/Script/DreamworldMods.ModController:MergeDataTables')
        if step >= 3:
            pins = {str(PIN.get_pin_name(p)): p for p in BEL.list_input_pins(node)}
            log(name, 'set', PIN.set_pin_value(pins['MergeIntoDataTable'], vanilla.get_path_name()), PIN.set_pin_value(pins['ToBeAddedDataTable'], mine.get_path_name()))
        if step >= 4:
            prev = ge.find_graph_entry_pin()
            for n in ge.list_all_nodes():
                if 'CallParentFunction' in n.get_class().get_name(): prev = BEL.find_then_pin(n)
            log(name, 'exec link', PIN.try_create_connection(prev, BEL.find_execute_pin(node)))
        ok = BEL.compile_blueprint(bp)
        log(name, 'compiled', ok, '-- about to save')
        log.f.flush()
        r = EAL.save_loaded_asset(bp)
        log(name, 'SAVED', r)
    for i, nm in enumerate(['A_empty', 'B_override', 'C_node', 'D_literals', 'E_linked']):
        mk(nm, i)
run('probe_mc', stage)
