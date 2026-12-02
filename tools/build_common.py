# Shared helpers for the EarlyGameTeePees Enhanced port (runs inside UnrealEditor-Cmd -run=pythonscript).
import unreal, json, os, sys, traceback

PROJ = 'Z:/mnt/moddrive/projects/EarlyGameTeePees'
EXPORTED = PROJ + '/exported/Mods/EarlyGameTeePees'
JSON = PROJ + '/json'
MOD = '/Game/Mods/EarlyGameTeePees'
OLD_MOD = '/Game/Mods/EarlyGameTeePees'

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

class Log:
    def __init__(self, name):
        self.f = open(f'{PROJ}/logs/{name}.result.log', 'w'); self.errors = 0; self.warnings = 0
    def __call__(self, *a):
        m = ' '.join(str(x) for x in a); self.f.write(m + '\n'); self.f.flush(); unreal.log('[TEEPEE] ' + m)
    def err(self, *a): self.errors += 1; self('ERROR', *a)
    def warn(self, *a): self.warnings += 1; self('WARN', *a)
    def close(self): self(f'SUMMARY errors={self.errors} warnings={self.warnings}'); self.f.close()

def load_json(rel):
    with open(f'{JSON}/{rel}.json', encoding='utf-8') as f: return json.load(f)

def props(export):
    return {p['name'] + (f"[{p['index']}]" if p.get('index') else ''): p['value'] for p in export.get('props') or []}

def main_export(j, name):
    for e in j['exports']:
        if e['name'] == name: return e
    return None

def ref_path(ref):
    """"Texture2D'/Game/X/Y.Y'" -> "/Game/X/Y" """
    if not ref or "'" not in ref: return None
    p = ref.split("'")[1]
    return p.split('.')[0]

# Legacy asset (by path) -> path in the Enhanced build.
SUBSTITUTE = {
    '/Game/Items/New-Placeables/Materials/tent_small_1': '/Game/Items/Placeables/Materials/MI_tent_small_1',
    '/Game/Items/New-Placeables/Materials/tent_small_roof_1': '/Game/Items/Placeables/Materials/MI_tent_small_1',
    '/Game/Items/New-Placeables/Textures/T_tent_spawn_roof_1_D': '/Game/Items/Placeables/Textures/T_tent_small_1_D',
    '/Game/Items/New-Placeables/Textures/T_tent_spawn_roof_1_M': '/Game/Items/Placeables/Textures/T_tent_small_1_M',
    '/Game/Items/New-Placeables/Textures/T_tent_spawn_roof_1_N': '/Game/Items/Placeables/Textures/T_tent_small_1_N',
    '/Game/Marketplace/BumpingPub/Meshes/M_Tavern_Inside_Bag_01': '/Game/Items/Placeables/Meshes/SM_loot_bag_small',
    '/Game/Marketplace/BumpingPub/Meshes/M_Tavern_Inside_Bag_05': '/Game/Items/Placeables/Meshes/SM_loot_bag_medium',
    '/Game/Marketplace/BumpingPub/Meshes/M_Tavern_Inside_Firewood_01': '/Game/Items/Placeables/Meshes/SM_small_firewood_pile',
    '/Game/Marketplace/BumpingPub/Meshes/M_Tavern_Inside_Spoon_01': None,   # dropped (tiny prop, no Enhanced mesh)
    '/Game/Mods/EarlyGameTeePees/P_Campfire_Smoke_Teepee_S': '/Game/VFX/Particle_Systems/Fire/P_ChimneySmoke',
    '/Game/Mods/EarlyGameTeePees/P_Campfire_Smoke_Teepee_S_Long': '/Game/VFX/Particle_Systems/Fire/P_ChimneySmoke',
    '/Game/Mods/EarlyGameTeePees/P_Campfire_Smoke_Teepee_Winding': '/Game/VFX/Particle_Systems/Smoke/P_IncenseSmoke',
    '/Game/Mods/EarlyGameTeePees/P_Teapot_Smoke_Teepee': '/Game/VFX/Particle_Systems/Fire/P_StoveSmokeSmoke2',
    '/Game/Mods/EarlyGameTeePees/P_WinterTeepee_Fire': '/Game/VFX/Particle_Systems/Fire/P_EXN_CampFire_01',
    '/Game/UI/Building/DT_ConstructionSubClassData': '/Game/UI/Data/DataTables/DT_ConstructionSubClassData',
    '/Game/Environment/Player_built/Materials/MI_T3_alchemy_bench_loose_assets': '/Game/Environment/Player_built/Materials/FLX/MI_T3_alchemy_bench_loose_assets',
    '/Game/Characters/NPCs/Hooved_Wild/Materials/Ml_elk': '/Game/Characters/NPCs/Hooved_Wild/Materials/FLX/MI_Elk',
}
DROP_SUFFIXES = ('_O',)  # Granite-era occlusion maps: not used in Enhanced

def resolve(path, log=None):
    """Map a legacy asset path to a loaded Enhanced asset (or None)."""
    if path is None: return None
    if path in SUBSTITUTE:
        path = SUBSTITUTE[path]
        if path is None: return None
    if path.split('/')[-1].endswith(DROP_SUFFIXES) and 'Texture' in path or path.endswith(DROP_SUFFIXES):
        return None
    if path.startswith('/Game/GraniteSDK/') or '/PM_' in path: return None
    a = unreal.load_asset(path)
    if a is None and log: log.warn('unresolved', path)
    return a

def run(name, fn):
    log = Log(name)
    try:
        fn(log)
    except Exception:
        log.err(traceback.format_exc())
    log.close()
