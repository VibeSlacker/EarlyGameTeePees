# Read-only 2026-12-01 (probe 8): storage checks without the game. Side-by-side vanilla chest vs our teepees:
# every read-only InteractableInterface getter, implemented interfaces, and the live inventory component state.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
PL = '/Game/Systems/Building/Placeables/'
ACTORS = [PL + 'BP_PL_Chest_Medium', PL + 'BP_PL_Bedroll_Clean', MOD + '/BP_PL_Small_TeePee_BR_01', MOD + '/BP_PL_Small_TeePee_Bed',
          MOD + '/BP_PL_Winter_Teepee_BR', MOD + '/BP_PL_Winter_Teepee_Bed']
SAFE = ('get', 'client_get', 'interactable_get', 'is_', 'can_', 'has_', 'should_')
UNSAFE = ('activate', 'cancel', 'set_', 'begin', 'end', 'on_', 'start', 'stop', 'server', 'multicast')

def stage(log):
    I = unreal.InteractableInterface
    CAMEL = ['ClientGetCraftingGUICenterPanel', 'ClientGetCraftingGUIRightPanel', 'GetIgnoreLineOfSightTest', 'GetInteractableBonusRange',
             'InteractableGetRepairUIModuleName', 'InteractableGetSimpleDisplayText', 'InteractableGetUIModuleName']
    meths0 = sorted(m for m in dir(I) if not m.startswith('_') and m.startswith(SAFE) and not any(u in m for u in UNSAFE)
                   and callable(getattr(I, m, None)) and m not in ('get_class', 'get_default_object', 'get_editor_property', 'get_fname',
                   'get_full_name', 'get_name', 'get_outer', 'get_outermost', 'get_package', 'get_path_name', 'get_typed_outer', 'get_world'))
    meths = CAMEL
    ifaces = [n for n in dir(unreal) if n.endswith('Interface') and isinstance(getattr(unreal, n), type)]
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    table = {}
    for p in ACTORS:
        name = p.split('/')[-1]
        a = eas.spawn_actor_from_class(unreal.load_asset(p).generated_class(), unreal.Vector(9000, 9000, 0))
        row = {}
        for m in meths:
            r = 'n/a'
            for args in ((None,), (), (None, None)):
                try: r = repr(a.call_method(m, args))[:70]; break
                except Exception as ex: r = 'ERR ' + str(ex)[:50]
            row[m] = r
        table[name] = row
        impl = []
        for n in ifaces:
            try:
                if unreal.SystemLibrary.does_implement_interface(a, getattr(unreal, n)): impl.append(n)
            except Exception: pass
        log('interfaces', name, impl)
        eas.destroy_actor(a); continue
        invs = a.get_components_by_class(unreal.ItemInventory) if hasattr(unreal, 'ItemInventory') else a.get_components_by_class(unreal.ItemInventoryReplicateToAll)
        for c in invs:
            st = {}
            for k in ('inventory_type', 'max_item_count', 'max_item_list_size', 'component_tags', 'loot_container_class'):
                try: st[k] = str(c.get_editor_property(k))[:60]
                except Exception as ex: st[k] = 'n/a'
            for fn in ('get_populated_item_count', 'get_max_item_count', 'get_inventory_type'):
                try: st[fn] = str(getattr(c, fn)())[:40]
                except Exception as ex: st[fn] = 'n/a'
            log('inventory', name, c.get_name(), c.get_class().get_name(), st)
        if not invs: log('inventory', name, 'NONE')
        log('storage comps', name, [c.get_name() for c in a.get_components_by_class(unreal.ActorComponent) if 'Storage' in c.get_class().get_name() or 'SpawnPoint' in c.get_class().get_name()])
        eas.destroy_actor(a)
    chest = table['BP_PL_Chest_Medium']
    for m in meths:
        vals = {n: table[n][m] for n in table}
        diff = any(vals[n] != chest[m] for n in vals if 'TeePee' in n or 'Teepee' in n)
        log('DIFF' if diff else 'same', m, vals)
run('probe8b', stage)
