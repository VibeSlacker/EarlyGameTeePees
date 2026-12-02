# Stage 1b: assign materials to the imported meshes (mesh's own glTF slot name first, then legacy slot name).
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
import re

def stage(log):
    # every material instance we built, by asset name
    ours = {}
    for a in EAL.list_assets(MOD, recursive=True):
        p = a.split('.')[0]
        ours.setdefault(p.split('/')[-1], p)
    for r, _, fs in os.walk(EXPORTED):
        for f in fs:
            if not f.endswith('.gltf'): continue
            rel = os.path.relpath(os.path.join(r, f), EXPORTED).replace('\\', '/')[:-5]
            mesh = unreal.load_asset(f'{MOD}/{rel}')
            if not mesh: log.err('mesh missing', rel); continue
            j = load_json(rel); e = main_export(j, rel.split('/')[-1]); lp = props(e)
            slots = [{x['name']: x['value'] for x in it}.get('MaterialSlotName') for it in (lp.get('StaticMaterials') or {}).get('items', [])]
            imported = {}
            for imp in j['imports']:
                m = re.match(r"(Material\w*)'(/Game/[^'.]+)\.", imp)
                if m: imported[m.group(2).split('/')[-1]] = m.group(2)
            sm = mesh.get_editor_property('static_materials')
            for i, s in enumerate(sm):
                cur = s.get_editor_property('material_interface')
                # 2026-12-01 texture fix: the mesh was imported from the UModel glTF, so its own slot name IS the legacy
                # material (tent_Croc_Outside, tent_small_2_606...) in the right order. Try it first; legacy slot names
                # (tent_small_1...) come in another order on some shells and all resolved to vanilla MI_tent_small_1.
                # dummy_material_* = UModel couldn't resolve a vanilla material -> fall back to the legacy slot name.
                ue_slot = str(s.get_editor_property('material_slot_name'))
                if ue_slot.startswith('dummy_material'): ue_slot = None
                names = [ue_slot, slots[i] if i < len(slots) else None, cur.get_name() if cur else None]
                mat = None
                for n in names:
                    if not n: continue
                    n2 = re.sub(r'(_606)\d+$', r'\1', n)
                    n3 = re.sub(r'\.\d+$', '', n)            # Blender-style "Ml_elk.001"
                    n4 = re.sub(r'_Ins$', '', n)             # tent_small_1_Ins (inside variant) -> tent_small_1
                    for cand in (n, n2, n3, n4):
                        if cand in ('tent_small_1', 'tent_small_roof_1') and cand not in imported:
                            imported[cand] = '/Game/Items/New-Placeables/Materials/' + cand
                        if cand == 'Ml_elk' and cand not in imported:
                            imported[cand] = '/Game/Characters/NPCs/Hooved_Wild/Materials/Ml_elk'
                        if cand in ours and not ours[cand].startswith(f'{MOD}/_import'):
                            mat = unreal.load_asset(ours[cand]); break
                        if cand in imported:
                            mat = resolve(imported[cand], log); break
                    if mat: break
                if mat: mesh.set_material(i, mat); log('slot', rel, i, names[0] or names[1], '->', mat.get_path_name())
                else: log.warn('slot unresolved', rel, i, names)
            # drop auto-created materials still referenced? (imported ones were deleted with _import)
            EAL.save_loaded_asset(mesh)

run('stage1b', stage)
