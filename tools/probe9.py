# Read-only 2026-12-01 (probe 9): (a) texture fix stuck on the saved shells; (b) can this kit's Python add an interface
# to a Blueprint (storage plan branch 2B)? (c) which functions the two chest interfaces declare and what the chest returns.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
def stage(log):
    for rel in ('Small/SM_Small_TeePee_01', 'Small/SM_Small_TeePee_Winter', 'Large/SM_Large_TeePee_Swamp', 'Medium/SM_Med_TeePee_03'):
        m = unreal.load_asset(f'{MOD}/{rel}')
        log('mesh', rel, [(str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name()) for s in m.get_editor_property('static_materials')])
    BEL = unreal.BlueprintEditorLibrary
    log('BEL', [n for n in dir(BEL) if not n.startswith('_')])
    for k in dir(unreal):
        if 'interface' in k.lower() and ('blueprint' in k.lower() or 'editor' in k.lower()): log('api', k)
    for n in ('ShareableInventoryInterface', 'AggregatableInventoryContainerInterface'):
        c = getattr(unreal, n, None)
        log('iface', n, c is not None, [m for m in dir(c) if not m.startswith('_') and m not in dir(unreal.Object)] if c else None)
    b = unreal.load_asset('/Game/Systems/Building/Placeables/BP_PlaceableItemContainer')
    for a in ('implemented_interfaces',):
        try: log('container', a, b.get_editor_property(a))
        except Exception as ex: log('container', a, 'n/a', str(ex)[:120])
run('probe9', stage)
