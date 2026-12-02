# Runs inside UnrealEditor-Cmd (-run=pythonscript). Test: import one tent mesh + its textures into the mod.
import unreal, os

SRC = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/exported/Mods/EarlyGameTeePees'
DST = '/Game/Mods/EarlyGameTeePees'
log = open('Z:/mnt/moddrive/projects/EarlyGameTeePees/ue_test_import.log', 'w')
def say(*a):
    m = ' '.join(str(x) for x in a); unreal.log('[TEEPEE] ' + m); log.write(m + '\n'); log.flush()

say('engine', unreal.SystemLibrary.get_engine_version())
tasks = []
def task(src, dst_path):
    t = unreal.AssetImportTask()
    t.filename = src; t.destination_path = dst_path
    t.automated = True; t.save = True; t.replace_existing = True
    tasks.append(t)

task(SRC + '/Small/SM_Small_TeePee_01.gltf', DST + '/Small')
for tex in ['T_tent_small_1_606_D', 'T_tent_small_1_606_N', 'T_tent_small_1_606_M']:
    for r, _, fs in os.walk(SRC):
        if tex + '.png' in fs:
            task(r.replace('\\', '/') + '/' + tex + '.png', DST + r.replace('\\', '/')[len(SRC):])
say('tasks', [(t.filename, t.destination_path) for t in tasks])
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    say('RESULT', t.filename, '->', list(t.imported_object_paths))
for p in unreal.EditorAssetLibrary.list_assets(DST, recursive=True):
    say('ASSET', p)
log.close()
