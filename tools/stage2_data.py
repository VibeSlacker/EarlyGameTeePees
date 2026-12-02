# Stage 2: DataTables (Item/Recipe/Feat/Subclass) + ModController with the MergeDataTables graph.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *

DFL = unreal.DataTableFunctionLibrary
BEL = unreal.BlueprintEditorLibrary
PIN = unreal.BlueprintGraphPinLibrary

TABLES = [  # (legacy table, vanilla table to merge into)
    ('TeePee_606_ItemTable', '/Game/Items/ItemTable'),
    ('TeePee_606_RecipeTable', '/Game/Items/Recipes/RecipesTable'),
    ('TeePee_606_FeatTable', '/Game/Items/Feats/FeatTable'),
    ('Teepee_SubclassTable', '/Game/UI/Data/DataTables/DT_ConstructionSubClassData'),
]

def esc(s): return s.replace('\\', '\\\\').replace('"', '\\"')

def feat_category_names(log):
    # Enhanced exports categories as names; legacy stored the enum index.
    for n in dir(unreal):
        if 'featcategor' in n.lower():
            e = getattr(unreal, n)
            try:
                members = [m for m in dir(e) if m.isupper() or (m[:1].isupper() and not m.startswith('_'))]
                vals = {}
                for m in members:
                    v = getattr(e, m)
                    if hasattr(v, 'value'): vals[int(v.value)] = m
                if vals: log('feat enum', n, vals); return vals
            except Exception as ex:
                log.warn('enum probe', n, ex)
    return {}

def convert(v, col, template_val, feat_cats):
    if isinstance(v, dict) and 'text' in v:
        return f'NSLOCTEXT("{esc(v["ns"])}", "{esc(v["key"])}", "{esc(v["text"])}")'
    if isinstance(v, str):
        if '::' in v and not v.startswith('/'): return v.split('::', 1)[1]
        if v == '': return 'None' if isinstance(template_val, str) and template_val in ('None', '') else v
        return v
    if col == 'Categories' and isinstance(v, list):
        # Enhanced has 10 categories; legacy index 18 no longer exists. Tents/bedrolls live under Survival
        # (same as the vanilla Survivalist feat).
        return ['Survival' if isinstance(x, int) else x for x in v]
    return v

FORCE_REFILL = False  # True = rewrite tables even when their row names already match
KEY = 'RowKey'  # ItemTableRow has its own 'Name' column, so the JSON row key can't be 'Name'

def stage(log):
    if EAL.does_directory_exist(MOD + '/_probe'): log('deleted probe assets', EAL.delete_directory(MOD + '/_probe'))
    feat_cats = feat_category_names(log)
    made = {}
    for legacy, vanilla_path in TABLES:
        vanilla = unreal.load_asset(vanilla_path)
        if not vanilla: log.err('vanilla table missing', vanilla_path); continue
        struct = DFL.get_data_table_row_struct(vanilla)
        template = json.loads(DFL.export_data_table_to_json_string(vanilla))[0]
        j = load_json(legacy); e = main_export(j, legacy)
        rows = []
        for r in e['rows']:
            row = {KEY: r['row']}
            for p in r['props']:
                col = p['name']
                if col not in template:
                    if p['value'] not in (0, 0.0, '', [], False, 'None', None): log.warn('column not in Enhanced', legacy, col, str(p['value'])[:80])
                    continue
                row[col] = convert(p['value'], col, template.get(col), feat_cats)
            rows.append(row)
        path = f'{MOD}/{legacy}'
        if EAL.does_asset_exist(path):
            # Referenced by the ModController, so it can't be deleted unattended: reuse it, rows get replaced below.
            dt = unreal.load_asset(path)
            if dt and DFL.get_data_table_row_struct(dt) != struct: log.err('existing table has wrong struct', legacy); continue
            if not FORCE_REFILL and sorted(map(str, DFL.get_data_table_row_names(dt))) == sorted(r[KEY] for r in rows):
                log('table', legacy, 'already has the right rows, left untouched'); made[legacy] = (dt, vanilla); continue
        else:
            fac = unreal.DataTableFactory(); fac.set_editor_property('struct', struct)
            dt = TOOLS.create_asset(legacy, MOD, unreal.DataTable, fac)
        if dt is None: log.err('could not create table', legacy); continue
        try: dt.set_editor_property('import_key_field', KEY)
        except Exception as ex: log.err('cannot set import_key_field', legacy, ex); continue
        ok = DFL.fill_data_table_from_json_string(dt, json.dumps(rows))
        n = len(DFL.get_data_table_row_names(dt))
        (log if ok and n == len(rows) else log.err)('table', legacy, 'rows', n, '/', len(rows), 'ok', ok)
        EAL.save_loaded_asset(dt)
        made[legacy] = (dt, vanilla)
        # round-trip check of one row
        log('rownames', [str(x) for x in DFL.get_data_table_row_names(dt)][:5], 'expected', [r[KEY] for r in rows][:5])
        if sorted(str(x) for x in DFL.get_data_table_row_names(dt)) != sorted(r[KEY] for r in rows): log.err('row names do not match legacy', legacy)
        log('row0', json.dumps(json.loads(DFL.export_data_table_to_json_string(dt))[0])[:600])

    # ---------- ModController ----------
    path = f'{MOD}/TeePee_606_ModController'
    # Edit in place: deleting + recreating the controller at the same path crashed every later save (2026-11-29).
    if EAL.does_asset_exist(path):
        bp = unreal.load_asset(path)
    else:
        bp = BEL.create_blueprint_asset_with_parent(path, unreal.ModController)
    graph = BEL.find_graph(bp, 'ModDataTableOperations') or BEL.add_function_override(bp, 'ModDataTableOperations')
    ge = unreal.BlueprintGraphEditor.get_graph_editor(graph)
    old = [n for n in ge.list_all_nodes() if 'CallFunction' in n.get_class().get_name()]
    if old: ge.remove_nodes(old); log('removed old merge nodes', len(old))
    prev = ge.find_graph_entry_pin()
    for n in ge.list_all_nodes():
        if 'CallParentFunction' in n.get_class().get_name():
            prev = BEL.find_then_pin(n); log('chaining after parent call')
    x = 400
    for legacy, (dt, vanilla) in made.items():
        node = ge.add_call_function_node('/Script/DreamworldMods.ModController:MergeDataTables')
        if not node: log.err('could not create MergeDataTables node'); break
        # no set_node_pos: in this kit it makes the later save crash (bisected 2026-11-29)
        exec_in = BEL.find_execute_pin(node)
        if not PIN.try_create_connection(prev, exec_in): log.err('exec link failed', legacy)
        pins = {str(PIN.get_pin_name(p)): p for p in BEL.list_input_pins(node)}
        log('pins', list(pins))
        a = pins.get('MergeIntoDataTable'); b = pins.get('ToBeAddedDataTable')
        if not (a and b): log.err('merge pins not found', list(pins)); break
        ok1 = PIN.set_pin_value(a, vanilla.get_path_name()); ok2 = PIN.set_pin_value(b, dt.get_path_name())
        log('merge', vanilla.get_path_name(), '<-', dt.get_path_name(), ok1, ok2, PIN.get_pin_value(a), PIN.get_pin_value(b))
        if not (ok1 and ok2): log.err('pin literal rejected', legacy)
        prev = BEL.find_then_pin(node)
    ok = BEL.compile_blueprint(bp)
    # Same check Funcom's MergeDataTableValidator does on save: no shared row names.
    for legacy, (dt, vanilla) in made.items():
        clash = set(map(str, DFL.get_data_table_row_names(dt))) & set(map(str, DFL.get_data_table_row_names(vanilla)))
        (log.err if clash else log)('row-name clash check', legacy, 'vs', vanilla.get_name(), sorted(clash)[:10])
    errs = [n.get_name() for n in ge.list_nodes_with_errors()]
    (log if ok and not errs else log.err)('ModController compiled', ok, 'error nodes', errs)
    EAL.save_loaded_asset(bp)

run('stage2', stage)
