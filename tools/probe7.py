# Read-only 2026-12-01 (probe 7): game log on opening a teepee: "CraftingGUIBase::SetInteractingActor::CenterPanel
# requested invalid row 'None' from DT_CraftingGUIPanelTable". Where does a chest name its GUI panel row?
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
DFL = unreal.DataTableFunctionLibrary
PL = '/Game/Systems/Building/Placeables/'
KEYS = ('gui', 'panel', 'craft', 'station', 'widget', 'menu', 'container', 'inventory', 'interact')

def props(o):
    out = {}
    for a in dir(o):
        if a.startswith('_') or not any(k in a.lower() for k in KEYS): continue
        try: v = o.get_editor_property(a)
        except Exception: continue
        if callable(v): continue
        out[a] = str(v)[:120]
    return out

def stage(log):
    dt = unreal.load_asset('/Game/UI/Data/DataTables/DT_CraftingGUIPanelTable')
    log('panel table struct', DFL.get_data_table_row_struct(dt).get_name() if dt else None)
    rows = json.loads(DFL.export_data_table_to_json_string(dt))
    log('panel rows', len(rows), [r.get('Name') for r in rows])
    if rows: log('panel row0', json.dumps(rows[0])[:600])
    # every asset that references the panel table
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    refs = ar.get_referencers('/Game/UI/Data/DataTables/DT_CraftingGUIPanelTable', unreal.AssetRegistryDependencyOptions())
    log('panel table referencers', [str(r) for r in refs][:40])
    # CDOs + components: chest vs ours
    for p in (PL + 'BP_PL_Chest_Medium', PL + 'BP_PlaceableItemContainer', PL + 'BP_PL_Bedroll_Clean', PL + 'BP_PL_RespawnPoint',
              MOD + '/BP_PL_Small_TeePee_BR_01', MOD + '/BP_PL_Small_TeePee_Bed'):
        b = unreal.load_asset(p)
        cdo = unreal.get_default_object(b.generated_class())
        log('cdo', p.split('/')[-1], props(cdo))
        for h in SDS.k2_gather_subobject_data_for_blueprint(b):
            o = SD.get_object_for_blueprint(SD.get_data(h), b)
            if o and any(k in o.get_class().get_name().lower() for k in ('bac', 'inventory', 'storage')):
                log('   comp', o.get_name(), o.get_class().get_name(), props(o))
    # item table rows: vanilla chest vs ours
    it = unreal.load_asset('/Game/Items/ItemTable')
    allrows = json.loads(DFL.export_data_table_to_json_string(it))
    want = {'80851', '80758076', '80758091', '12001', '12002'}
    for r in allrows:
        if str(r.get('Name')) in want or str(r.get('RowName', '')) in want:
            log('itemrow', r.get('Name'), {k: str(v)[:80] for k, v in r.items() if any(x in k.lower() for x in KEYS + ('type', 'category', 'size', 'class'))})
    mt = unreal.load_asset(MOD + '/TeePee_606_ItemTable')
    if mt:
        for r in json.loads(DFL.export_data_table_to_json_string(mt))[:3]:
            log('moditemrow', r.get('Name'), {k: str(v)[:80] for k, v in r.items() if any(x in k.lower() for x in KEYS + ('type', 'category', 'size', 'class'))})
    else: log.err('mod item table not found', MOD + '/TeePee_606_ItemTable')
run('probe7', stage)
