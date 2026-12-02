# 2026-11-30: give every teepee shell the legacy collision (wall panels with a door gap) via a complex collision mesh.
# Imports collision/<rel>_COL.gltf (made by make_collision_gltf.py) to /Game/Mods/EarlyGameTeePees/Collision/<name>_COL
# and sets it as the shell mesh's ComplexCollisionMesh (shell stays complex-as-simple). Logs bounds to check alignment.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
COLDIR = PROJ + '/collision'
def b(m):
    x = m.get_bounds(); o, e = x.origin, x.box_extent
    return f'x[{o.x-e.x:.0f},{o.x+e.x:.0f}] y[{o.y-e.y:.0f},{o.y+e.y:.0f}] z[{o.z-e.z:.0f},{o.z+e.z:.0f}]'
def stage(log):
    rels = []
    for r, _, fs in os.walk(COLDIR):
        for f in fs:
            if f.endswith('_COL.gltf') and re.match(r'SM_(Small|Med|Large)_TeePee', f):
                rels.append(os.path.relpath(os.path.join(r, f), COLDIR).replace('\\', '/')[:-len('_COL.gltf')])
    for rel in sorted(rels):
        name = rel.split('/')[-1] + '_COL'; target = f'{MOD}/Collision/{rel}_COL'; tmp = f'{MOD}/_import/{name}'
        shell = unreal.load_asset(f'{MOD}/{rel}')
        if not shell: log.err('shell mesh missing', rel); continue
        if EAL.does_directory_exist(tmp): EAL.delete_directory(tmp)
        if not EAL.does_asset_exist(target):
            t = unreal.AssetImportTask(); t.filename = f'{COLDIR}/{rel}_COL.gltf'; t.destination_path = tmp
            t.automated = True; t.save = False; t.replace_existing = True
            TOOLS.import_asset_tasks([t])
            ms = [p for p in t.imported_object_paths if isinstance(unreal.load_asset(p), unreal.StaticMesh)]
            if not ms: log.err('no collision mesh imported', rel, list(t.imported_object_paths)); continue
            if not EAL.rename_asset(ms[0].split('.')[0], target): log.err('rename failed', rel); continue
        col = unreal.load_asset(target)
        try:
            shell.set_editor_property('complex_collision_mesh', col)
        except Exception as ex:
            log.err('complex_collision_mesh not settable', rel, ex, [a for a in dir(shell) if 'collision' in a.lower()]); continue
        bs = shell.get_editor_property('body_setup')
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        try: bs.set_editor_property('double_sided_geometry', True)
        except Exception as ex: log.warn('double sided', rel, ex)
        EAL.save_loaded_asset(col); EAL.save_loaded_asset(shell)
        log('collision set', rel, 'shell', b(shell), 'col', b(col), 'now', shell.get_editor_property('complex_collision_mesh').get_name())
        if EAL.does_directory_exist(tmp): EAL.delete_directory(tmp)
    if EAL.does_directory_exist(f'{MOD}/_import'): EAL.delete_directory(f'{MOD}/_import')
    for a in EAL.list_assets(f'{MOD}/Collision', recursive=True): log('ASSET', a)
import re
run('stage_collision', stage)
