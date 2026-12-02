# Stage 1: textures, material instances, static meshes.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *

def walk_exported(ext):
    for r, _, fs in os.walk(EXPORTED):
        for f in fs:
            if f.endswith(ext):
                rel = os.path.relpath(os.path.join(r, f), EXPORTED).replace('\\', '/')
                yield rel[:-len(ext)]   # e.g. Small/SM_Small_TeePee_01

def legacy_class(rel):
    try:
        j = load_json(rel)
    except FileNotFoundError:
        return None, None
    e = main_export(j, rel.split('/')[-1])
    return (e['class'] if e else None), (props(e) if e else {})

def stage(log):
    # ---------- textures ----------
    tasks = []
    tex_rels = [r for r in walk_exported('.png') if legacy_class(r)[0] and 'Texture2D' in legacy_class(r)[0]]
    for rel in tex_rels:
        t = unreal.AssetImportTask()
        t.filename = f'{EXPORTED}/{rel}.png'; t.destination_path = MOD + ('/' + os.path.dirname(rel) if '/' in rel else '')
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for rel in tex_rels:
        tex = unreal.load_asset(f'{MOD}/{rel}')
        if not tex: log.err('texture missing after import', rel); continue
        _, p = legacy_class(rel)
        cs = str(p.get('CompressionSettings', ''))
        if 'Normalmap' in cs or rel.endswith('_N'):
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tex.set_editor_property('srgb', False)
        elif 'Masks' in cs or rel.endswith('_M'):
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS); tex.set_editor_property('srgb', False)
        if p.get('SRGB') is False: tex.set_editor_property('srgb', False)
        EAL.save_loaded_asset(tex)
    log('textures', len(tex_rels))

    # ---------- material instances ----------
    mic_rels = []
    for r, _, fs in os.walk(JSON):
        for f in fs:
            if not f.endswith('.json') or f.startswith('_'): continue
            rel = os.path.relpath(os.path.join(r, f), JSON).replace('\\', '/')[:-5]
            c, p = legacy_class(rel)
            if c and 'MaterialInstanceConstant' in c: mic_rels.append((rel, p))
    hardalpha = '/Game/Marketplace/BumpingPub/Materials/BasicMaterial_hardalpha'
    for rel, p in mic_rels:
        path = f'{MOD}/{rel}'
        if EAL.does_asset_exist(path): EAL.delete_asset(path)
        mic = TOOLS.create_asset(rel.split('/')[-1], os.path.dirname(path), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        parent_path = ref_path(p.get('Parent'))
        remap = {}
        overrides = {}
        if parent_path == hardalpha:
            parent_path = '/Game/Base/Materials/M_Conan_Legacy_Material_Rebuilt_1K'
            remap = {'DiffuseMap': 'Diffuse 1', 'NormalMap': 'Normal 1', 'RGBMap': None}
            overrides = {'TwoSided': True, 'BlendMode': 'BLEND_Masked'}
        parent = unreal.load_asset(parent_path) if parent_path else None
        if not parent: log.err('MIC parent missing', rel, parent_path); continue
        MEL.set_material_instance_parent(mic, parent)
        for it in (p.get('TextureParameterValues') or {}).get('items', []):
            d = {x['name']: x['value'] for x in it}; n = remap.get(d['ParameterName'], d['ParameterName'])
            if n is None: continue
            tp = ref_path(d['ParameterValue'])
            tex = unreal.load_asset(tp) if tp and tp.startswith(MOD) else resolve(tp, log)
            if tex: MEL.set_material_instance_texture_parameter_value(mic, n, tex)
            elif tp and not tp.endswith('_O'): log.warn('MIC texture dropped', rel, n, tp)
        for it in (p.get('ScalarParameterValues') or {}).get('items', []):
            d = {x['name']: x['value'] for x in it}; n = remap.get(d['ParameterName'], d['ParameterName'])
            if n: MEL.set_material_instance_scalar_parameter_value(mic, n, d['ParameterValue'])
        for it in (p.get('VectorParameterValues') or {}).get('items', []):
            d = {x['name']: x['value'] for x in it}; v = d['ParameterValue']
            MEL.set_material_instance_vector_parameter_value(mic, d['ParameterName'], unreal.LinearColor(*v))
        for x in p.get('BasePropertyOverrides') or []:
            if x['name'] == 'TwoSided': overrides['TwoSided'] = x['value']
            if x['name'] == 'BlendMode': overrides['BlendMode'] = x['value']
        if overrides:
            bpo = mic.get_editor_property('base_property_overrides')
            if 'TwoSided' in overrides:
                bpo.set_editor_property('override_two_sided', True); bpo.set_editor_property('two_sided', bool(overrides['TwoSided']))
            if 'BlendMode' in overrides:
                bpo.set_editor_property('override_blend_mode', True)
                bpo.set_editor_property('blend_mode', getattr(unreal.BlendMode, overrides['BlendMode'].upper()))
            mic.set_editor_property('base_property_overrides', bpo)
        MEL.update_material_instance(mic)
        EAL.save_loaded_asset(mic)
    log('material instances', len(mic_rels))

    # ---------- static meshes ----------
    mesh_rels = list(walk_exported('.gltf'))
    for rel in mesh_rels:
        name = rel.split('/')[-1]; target = f'{MOD}/{rel}'
        tmp = f'{MOD}/_import/{name}'
        if EAL.does_asset_exist(target): EAL.delete_asset(target)
        if EAL.does_directory_exist(tmp): EAL.delete_directory(tmp)
        t = unreal.AssetImportTask(); t.filename = f'{EXPORTED}/{rel}.gltf'; t.destination_path = tmp
        t.automated = True; t.save = False; t.replace_existing = True
        TOOLS.import_asset_tasks([t])
        meshes = [p for p in t.imported_object_paths if '/StaticMeshes/' in p or isinstance(unreal.load_asset(p), unreal.StaticMesh)]
        if not meshes: log.err('no mesh imported', rel, list(t.imported_object_paths)); continue
        src = meshes[0].split('.')[0]
        if not EAL.rename_asset(src, target): log.err('rename failed', src, target); continue
        mesh = unreal.load_asset(target)
        # material slots: imported slot names are the legacy material asset names
        _, lp = legacy_class(rel)
        legacy_slots = []
        for it in (lp.get('StaticMaterials') or {}).get('items', []):
            d = {x['name']: x['value'] for x in it}
            legacy_slots.append((d.get('MaterialSlotName'), ref_path(d.get('MaterialInterface'))))
        by_asset_name = {(mp or '').split('/')[-1]: mp for _, mp in legacy_slots}
        sm = mesh.get_editor_property('static_materials')
        for i, s in enumerate(sm):
            slot = str(s.get_editor_property('material_slot_name'))
            mi = s.get_editor_property('material_interface')
            mname = mi.get_name() if mi else slot
            lpath = by_asset_name.get(mname) or by_asset_name.get(slot)
            if lpath is None and i < len(legacy_slots): lpath = legacy_slots[i][1]
            mat = unreal.load_asset(lpath) if lpath and lpath.startswith(MOD) and EAL.does_asset_exist(lpath) else resolve(lpath, log)
            if mat: mesh.set_material(i, mat)
            else: log.warn('mesh slot unresolved', rel, i, slot, mname, lpath)
        bs = mesh.get_editor_property('body_setup')
        if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(mesh)
        EAL.delete_directory(tmp)
    if EAL.does_directory_exist(f'{MOD}/_import'): EAL.delete_directory(f'{MOD}/_import')
    # remove the earlier test-import leftovers
    for leftover in [f'{MOD}/Small/SM_Small_TeePee_01/']:
        if EAL.does_directory_exist(leftover): EAL.delete_directory(leftover)
    log('meshes', len(mesh_rels))
    for a in EAL.list_assets(MOD, recursive=True): log('ASSET', a)

run('stage1', stage)
