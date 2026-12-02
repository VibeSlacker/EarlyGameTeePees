# Probe what this Conan Dev Kit's Python exposes for the port.
import unreal
out = open('Z:/mnt/moddrive/projects/EarlyGameTeePees/ue_probe.log', 'w')
def say(*a): out.write(' '.join(str(x) for x in a) + '\n'); out.flush()

for cls in ['BlueprintEditorLibrary', 'SubobjectDataSubsystem', 'SubobjectDataBlueprintFunctionLibrary', 'DataTableFunctionLibrary',
            'EditorAssetLibrary', 'EditorAssetSubsystem', 'KismetEditorUtilities', 'BlueprintFactory', 'K2Node_CallFunction',
            'EdGraph', 'EdGraphNode', 'EdGraphPin', 'BlueprintGraphLibrary', 'EditorUtilityLibrary', 'ModController',
            'AssetToolsHelpers', 'InterchangeGenericAssetsPipeline', 'MaterialEditingLibrary']:
    c = getattr(unreal, cls, None)
    say('==', cls, 'MISSING' if c is None else '')
    if c is not None:
        say('  ', [m for m in dir(c) if not m.startswith('_')])

# Is the vanilla parent loadable, and what are its SCS components?
for p in ['/Game/Systems/Building/Placeables/BP_PL_SurvivalistTent', '/Game/Systems/Building/Placeables/BP_PL_Bedroll_Clean',
          '/Game/Systems/Building/Placeables/BP_PL_RespawnPoint', '/Game/Items/ItemTable', '/Game/Items/Recipes/RecipesTable',
          '/Game/Items/Feats/FeatTable', '/Game/UI/Building/DT_ConstructionSubClassData']:
    a = unreal.load_asset(p)
    say('LOAD', p, type(a).__name__ if a else None)
    if isinstance(a, unreal.DataTable):
        say('   rowstruct', a.get_editor_property('row_struct').get_name(), 'rows', len(unreal.DataTableFunctionLibrary.get_data_table_row_names(a)))
        try:
            names = unreal.DataTableFunctionLibrary.get_data_table_row_names(a)
            say('   sample row json', unreal.DataTableFunctionLibrary.export_data_table_to_json_string(a)[:3000] if hasattr(unreal.DataTableFunctionLibrary, 'export_data_table_to_json_string') else 'no export fn')
        except Exception as e:
            say('   err', e)
out.close()
