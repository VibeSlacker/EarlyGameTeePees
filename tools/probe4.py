# Read-only 2026-11-30 (probe 4): storage slot count/tags + player camera boom + shell trace with collision forced on.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
import math
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
PL = '/Game/Systems/Building/Placeables/'
INV_ATTRS = ('max_item_count', 'max_item_list_size', 'component_tags', 'loot_container_class', 'inventory_type')

def tmpl(bp, var):
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SD.get_data(h)
        if str(SD.get_variable_name(d)) == var: return SD.get_object_for_blueprint(d, bp)

def dump_inv(log, label, o):
    out = {}
    for a in INV_ATTRS:
        try: out[a] = str(o.get_editor_property(a))[:120]
        except Exception as ex: out[a] = 'n/a ' + str(ex)[:50]
    log('inv', label, out)

def trace(world, s, e, tq, complex_):
    r = unreal.SystemLibrary.line_trace_single(world, s, e, tq, complex_, [], unreal.DrawDebugTrace.NONE, True)
    if r is None: return 'miss'
    try:
        t = r.to_tuple(); return ('HIT ' + (t[10].get_name()[:18] if len(t) > 10 and t[10] else '?')) if t[0] else 'miss'
    except Exception as ex: return 'err ' + str(ex)[:40]

def stage(log):
    # ---- storage
    for p, var in ((MOD + '/BP_PL_Small_TeePee_BR_01', 'ItemInventoryReplicateToAll'), (MOD + '/BP_PL_Small_TeePee_Bed', 'ItemInventoryReplicateToAll'),
                   (PL + 'BP_PL_Chest_Medium', 'PlaceableInventory'), (PL + 'BP_PlaceableItemContainer', 'PlaceableInventory'),
                   (PL + 'BP_PL_Icebox', 'PlaceableInventory')):
        bp = unreal.load_asset(p); o = tmpl(bp, var) if bp else None
        if o: dump_inv(log, p.split('/')[-1], o)
        else: log.err('no inventory template', p, var)
        if bp:
            cdo = unreal.get_default_object(bp.generated_class())
            try: log('   cdo template_id', cdo.get_editor_property('template_id'))
            except Exception: pass
    dump_inv(log, 'Default__ItemInventoryReplicateToAll', unreal.get_default_object(unreal.ItemInventoryReplicateToAll))
    dt = unreal.load_asset('/Game/Items/ItemTable')
    rows = json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(dt))
    sizes = {}
    for r in rows:
        n = r.get('Name') or r.get('RowKey') or ''
        cs = r.get('ItemContainerSize')
        if cs: sizes[str(r.get('RowName', n))] = (r.get('Name'), cs)
    log('itemtable rows with container size', len(sizes))
    for k in list(sizes)[:400]:
        nm = str(sizes[k][0])
        if any(w in nm.lower() for w in ('chest', 'box', 'tent', 'bedroll', 'bed', 'vault', 'crate', 'basket')): log('   size', k, nm[:50], sizes[k][1])
    # ---- camera boom on player character classes
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in ar.get_assets_by_path('/Game/Characters', recursive=True):
        n = str(ad.asset_name)
        if 'PlayerChar' not in n or not n.startswith('Base'): continue
        bp = unreal.load_asset(str(ad.package_name))
        if not isinstance(bp, unreal.Blueprint): continue
        for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
            o = SD.get_object_for_blueprint(SD.get_data(h), bp)
            if isinstance(o, unreal.SpringArmComponent):
                v = {}
                for a in ('probe_channel', 'probe_size', 'do_collision_test', 'target_arm_length', 'use_pawn_control_rotation'):
                    try: v[a] = str(o.get_editor_property(a))
                    except Exception as ex: v[a] = 'n/a'
                log('springarm', str(ad.package_name), o.get_name(), v)
    # ---- shell traces with collision forced on (editor spawns placeables with collision off)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for bpn in (MOD + '/BP_PL_Small_TeePee_Bed', MOD + '/BP_PL_Med_TeePee_01', PL + 'BP_PL_SurvivalistTent'):
        act = eas.spawn_actor_from_class(unreal.load_asset(bpn).generated_class(), unreal.Vector(5000, 5000, 0))
        for c in act.get_components_by_class(unreal.PrimitiveComponent):
            if c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION or isinstance(c, unreal.StaticMeshComponent):
                log('   comp', bpn.split('/')[-1], c.get_name()[:30], c.get_class().get_name()[:24], c.get_collision_profile_name(), c.get_collision_enabled())
        shells = [c for c in act.get_components_by_class(unreal.StaticMeshComponent) if c.get_editor_property('static_mesh')
                  and any(w in c.get_editor_property('static_mesh').get_name() for w in ('TeePee', 'Tent', 'tent'))]
        for c in shells: c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        loc = act.get_actor_location()
        for tq_name in ('TRACE_TYPE_QUERY2', 'TRACE_TYPE_QUERY1'):
            for complex_ in (False, True):
                hits = []
                for deg in range(0, 360, 45):
                    s = unreal.Vector(loc.x + 20, loc.y + 60, 150)
                    e = unreal.Vector(s.x + 600 * math.cos(math.radians(deg)), s.y + 600 * math.sin(math.radians(deg)), 150)
                    hits.append(f'{deg}:{trace(world, s, e, getattr(unreal.TraceTypeQuery, tq_name), complex_)}')
                log('trace', bpn.split('/')[-1], tq_name, 'complex' if complex_ else 'simple', hits)
        eas.destroy_actor(act)
run('probe4', stage)
