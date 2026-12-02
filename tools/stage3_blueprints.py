# Stage 3: rebuild the placeable Blueprints as children of their Enhanced parents, re-dressed from bp-summary/.
# 3a = the 11 tents/lodges/deco/smoke (no shelter logic). Bedrolls come in 3b (need the shelter graph).
# Never saves or edits a vanilla asset: every component edit is checked to live inside our own Blueprint.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *

BEL = unreal.BlueprintEditorLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SD = unreal.SubobjectDataBlueprintFunctionLibrary
SUMMARY = PROJ + '/bp-summary'

# Build order: mod-internal parents first.
STAGE3A = ['BP_PL_Lodge_01', 'BP_PL_Med_TeePee_01',
           'BP_PL_Lodge_02', 'BP_PL_Lodge_Swamp', 'BP_PL_Lodge_Vanilla', 'BP_PL_Lodge_Winter',
           'BP_PL_Med_HideSheltr', 'BP_PL_Med_SwampShelter', 'BP_PL_Med_Winter_TP',
           'BP_PL_Winding_Smoke', 'BP_PL_Deco_teePee_Tent', 'BP_PL_Deco_teePee_Winter']
STAGE3B = ['BP_PL_Small_TeePee_BR_01', 'BP_PL_Small_TeePee_BR_BU', 'BP_PL_Small_HideSheltr_BR', 'BP_PL_TeePee_BR_Swamp', 'BP_PL_Winter_Teepee_BR',
           'BP_PL_Small_TeePee_Bed', 'BP_PL_Small_HideSheltr_Bed', 'BP_PL_TeePee_Swamp_Bed', 'BP_PL_Winter_Teepee_Bed']
STAGE = globals().get('STAGE', '3a')
TARGETS = STAGE3B if STAGE == '3b' else STAGE3A
PL = '/Game/Systems/Building/Placeables/'
# Bedrolls: the legacy BPs carried a copy of the survivalist tent's shelter graph. Enhanced equivalent: a copy of
# Enhanced's BP_PL_SurvivalistTent reparented onto the bedroll / respawn class (probe: compiles clean, keeps
# Triggerbox + shelter EventGraph; respawn BeginPlay still runs). Bedrolls are built as children of these.
BASES = {PL + 'BP_PL_Bedroll_Clean': MOD + '/BP_TeePee_ShelterBase_Bedroll',
         PL + 'BP_PL_RespawnPoint': MOD + '/BP_TeePee_ShelterBase_Respawn'}

CDO_NAMES = {'ClaimRadiusFoliage': 'claim_radius_foliage', 'GrassRemovalRadius': 'grass_removal_radius',
             'IsContainerLockable': 'is_container_lockable', 'OccludesGrass': 'occludes_grass',
             'AffectedByDamageTiers': 'affected_by_damage_tiers', 'HideInteractMenuOption': 'hide_interact_menu_option',
             'Stacks': 'stacks','TemplateId': 'template_id', 'MaxHealth': 'max_health', 'ShowDirectionArrow': 'show_direction_arrow',
             'ClaimRadiusBuilding': 'claim_radius_building', 'AllowPlacementOnPlaceables': 'allow_placement_on_placeables',
             'm_HealthPool': 'm_health_pool'}
CDO_SKIP = {'BuildSockets', 'OwnerUniqueID', 'RootComponent', 'UberGraphFrame', 'TimerHandle'}
PROP_NAMES = {'StaticMesh': 'static_mesh', 'RelativeLocation': 'relative_location', 'RelativeRotation': 'relative_rotation',
              'RelativeScale3D': 'relative_scale3d', 'Template': 'template', 'Intensity': 'intensity',
              'AttenuationRadius': 'attenuation_radius', 'LightColor': 'light_color', 'SourceRadius': 'source_radius',
              'OverrideMaterials': 'override_materials', 'bHiddenInGame': 'hidden_in_game', 'bVisible': 'visible',
              'CastShadow': 'cast_shadow', 'BoxExtent': 'box_extent', 'SphereRadius': 'sphere_radius',
              'bAutoActivate': 'auto_activate', 'SkeletalMesh': 'skeletal_mesh', 'CanCharacterStepUpOn': 'can_character_step_up_on',
              'bGenerateOverlapEvents': 'generate_overlap_events', 'ComponentTags': 'component_tags',
              'AnimClass': 'anim_class'}
REF_PROPS = {'StaticMesh', 'Template', 'SkeletalMesh'}

def load_class(ref):
    """"BlueprintGeneratedClass'/Game/X/BP.BP_C'" or "Class'/Script/Engine.StaticMeshComponent'" -> class"""
    inner = ref.split("'")[1]
    if inner.startswith('/Script/'): return getattr(unreal, inner.split('.')[-1], None)
    return EAL.load_blueprint_class(inner.split('.')[0])

def val(key, v, log, where):
    if key in REF_PROPS:
        if not v: return None, True
        a = resolve(ref_path(v), log)
        return a, a is not None or SUBSTITUTE.get(ref_path(v), 1) is None
    if key == 'OverrideMaterials':
        out = []
        for m in (v.get('items') if isinstance(v, dict) else v) or []:
            out.append(resolve(ref_path(m), log) if m else None)
        return out, True
    if key in ('RelativeLocation', 'RelativeScale3D', 'BoxExtent'): return unreal.Vector(*v), True
    if key == 'RelativeRotation': return unreal.Rotator(pitch=v[0], yaw=v[1], roll=v[2]), True
    if key == 'LightColor': return unreal.Color(r=v[2], g=v[1], b=v[0], a=v[3]), True   # FColor bytes are B,G,R,A
    if key == 'CanCharacterStepUpOn':
        want = v.split('_', 1)[1].upper()          # ECB_No -> NO
        E = unreal.CanBeCharacterBase
        m = [n for n in dir(E) if n.isupper() and (n == want or n.endswith('_' + want))]
        if not m: log.warn('enum value not found', where, v, [n for n in dir(E) if n.isupper()]); return None, False
        return getattr(E, m[0]), True
    if key == 'ComponentTags': return [unreal.Name(x) for x in v], True
    if key == 'AnimClass':
        c = load_class(v) if v else None
        if v and c is None: log.warn('anim class missing', where, v); return None, False
        return c, True
    return v, True

def apply_props(obj, props, log, where):
    for k, v in props.items():
        if k == 'BodyInstance':
            prof = v.get('CollisionProfileName') if isinstance(v, dict) else None
            if prof:
                try: obj.set_collision_profile_name(prof)
                except Exception as ex: log.warn('collision', where, prof, ex)
            continue
        name = PROP_NAMES.get(k)
        if not name: log.warn('prop not mapped', where, k, str(v)[:60]); continue
        x, ok = val(k, v, log, where)
        if not ok: log.warn('ref unresolved, left as parent', where, k, str(v)[:90]); continue
        try: obj.set_editor_property(name, x)
        except Exception as ex: log.err('set prop', where, k, str(ex)[:200])

def ours(obj, bp_path):
    return obj is not None and obj.get_path_name().startswith(bp_path + '.')

def handles_by_name(bp):
    out = {}
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SD.get_data(h)
        out[str(SD.get_variable_name(d))] = (h, d)
    return out

# Fix 2026-11-30: the shelter bases are copies of BP_PL_SurvivalistTent, whose overrides of the master placeable
# components (ground-check boxes ~90 units down, a 5x-tall PlacementCheckBox, the vanilla tent mesh) came along.
# In game that made bedrolls float ~90 units with a survivalist tent inside, and respawn beds fail placement.
# Reset every inherited component (except the tent's own Triggerbox) to the vanilla bedroll/respawn values.
RESET_PROPS = ('relative_location', 'relative_rotation', 'relative_scale3d', 'box_extent', 'sphere_radius',
               'static_mesh', 'skeletal_mesh_asset', 'anim_class', 'hidden_in_game', 'visible')
RESET_SKIP = {'Triggerbox', 'RootComponent', 'None', 'BuildSockets'}

def reset_from_vanilla(bp, path, vanilla_path, log, name):
    van = unreal.load_asset(vanilla_path)
    if not van: log.err('vanilla parent missing', vanilla_path); return
    vh = handles_by_name(van); hs = handles_by_name(bp); n = 0
    for var, (h, d) in hs.items():
        if var in RESET_SKIP or var not in vh or not SD.is_inherited_component(d): continue
        obj = SD.get_object_for_blueprint(d, bp); src = SD.get_object_for_blueprint(vh[var][1], van)
        if src is None or not ours(obj, path): continue
        for pn in RESET_PROPS:
            try: obj.set_editor_property(pn, src.get_editor_property(pn)); n += 1
            except Exception: pass
        if isinstance(src, unreal.PrimitiveComponent):
            try: obj.set_collision_profile_name(src.get_collision_profile_name())
            except Exception as ex: log.warn('reset collision', name, var, ex)
    log('reset inherited comps from vanilla', name, vanilla_path.split('/')[-1], 'props set', n)

# Fix 2026-11-30 (in-game test): 'SecondarySpawnPoint?' on BP_BAC_SpawnPoints is the bedroll rule (one per player,
# a new one destroys the old). Legacy '(Bed)' teepees set it False (vanilla bed rules: many, bind one as spawn); the
# '(Bedroll)' ones left it True. Stage 3 never mapped it. Set it explicitly on all 9 shelter teepees.
def set_secondary(bp, path, name, want, log):
    hs = handles_by_name(bp)
    if 'BP_BAC_SpawnPoints' not in hs: log.err('no BP_BAC_SpawnPoints', name); return
    obj = SD.get_object_for_blueprint(hs['BP_BAC_SpawnPoints'][1], bp)
    if not ours(obj, path): log.err('spawn comp not ours', name); return
    for pn in ('secondary_spawn_point', 'SecondarySpawnPoint?', 'secondary_spawn_point_'):
        try:
            obj.set_editor_property(pn, want)
            log('secondary spawn', name, pn, '->', obj.get_editor_property(pn)); return
        except Exception: pass
    log.err('secondary spawn prop not settable', name, [a for a in dir(obj) if 'second' in a.lower()])

# Fix 2026-11-30: storage opened the player inventory but the teepee side was empty. Enhanced containers keep their
# inventory on BP_PlaceableItemContainer's 'PlaceableInventory'; copy every readable property from a vanilla chest's
# inventory template onto ours and log the differences.
CHEST = '/Game/Systems/Building/Placeables/BP_PL_Chest_Medium'
INV_SKIP = {'component_tags', 'asset_user_data'}
def copy_inventory(bp, path, name, log):
    hs = handles_by_name(bp)
    if 'ItemInventoryReplicateToAll' not in hs: return
    dst = SD.get_object_for_blueprint(hs['ItemInventoryReplicateToAll'][1], bp)
    chest = unreal.load_asset(CHEST); ch = handles_by_name(chest)
    if 'PlaceableInventory' not in ch: log.err('chest has no PlaceableInventory', list(ch)); return
    src = SD.get_object_for_blueprint(ch['PlaceableInventory'][1], chest)
    if not ours(dst, path) or src is None: log.err('inventory copy: bad objects', name); return
    diffs = []
    for a in dir(src):
        if a.startswith('_') or a in INV_SKIP: continue
        try: v = src.get_editor_property(a)
        except Exception: continue
        try:
            old = dst.get_editor_property(a)
            if str(old) != str(v): dst.set_editor_property(a, v); diffs.append(f'{a}: {str(old)[:40]} -> {str(v)[:40]}')
        except Exception as ex: diffs.append(f'{a}: set failed {str(ex)[:60]}')
    # Fix round 3: dir() misses these, and INV_SKIP dropped the tag. Every vanilla container (and the legacy teepees)
    # tag the inventory 'PlaceableInventory' and set BP_LootContainer; without them storage flashed open and closed.
    for a in ('component_tags', 'loot_container_class'):
        try:
            dst.set_editor_property(a, src.get_editor_property(a)); diffs.append(f'{a} -> {str(dst.get_editor_property(a))[:60]}')
        except Exception as ex: log.err('inventory set', name, a, str(ex)[:120])
    tags = [str(t) for t in dst.get_editor_property('component_tags')]
    (log if 'PlaceableInventory' in tags and dst.get_editor_property('loot_container_class') else log.err)('inventory tag/loot', name, tags)
    log('inventory copied from chest', name, 'changed', len(diffs), diffs)

def set_cdo(bp, cdo_src, log, name):
    cdo = unreal.get_default_object(bp.generated_class())
    for k, v in cdo_src.items():
        if k in CDO_SKIP: continue
        pn = CDO_NAMES.get(k)
        if not pn: log.warn('cdo prop not mapped', name, k, str(v)[:80]); continue
        try:
            if k == 'm_HealthPool':
                items = []
                for it in v.get('items', []):
                    f = {x['name']: x['value'] for x in it}
                    e = unreal.BuildableHealthEntry()
                    txt = '(' + ','.join(f'{fk}={fv}' for fk, fv in f.items()) + ')'
                    if not e.import_text(txt): log.err('health entry import_text failed', name, txt); continue
                    items.append(e)
                v = items
            cdo.set_editor_property(pn, v)
        except Exception as ex:
            if 'Failed to find property' in str(ex):
                key = k.lower().lstrip('b').replace('_', '')
                cand = [a for a in dir(cdo) if not a.startswith('_') and key in a.lower().replace('_', '')]
                log.warn('cdo prop not in Enhanced, skipped', name, k, v, 'candidates', cand)
            else:
                log.err('cdo set', name, k, str(ex)[:200])

def build(name, log):
    s = json.load(open(f'{SUMMARY}/{name}.json'))
    path = f'{MOD}/{name}'
    sp = s['parent'] or ''
    if not sp:   # bpsummary missed the super for the bedrolls; take it from the full dump
        e = main_export(load_json(name), name + '_C'); sp = (e or {}).get('super') or ''
    vanilla = None
    for legacy_parent, base in BASES.items():
        if legacy_parent + '.' in sp:
            sp = f"BlueprintGeneratedClass'{base}.{base.split('/')[-1]}_C'"; vanilla = legacy_parent
    parent = load_class(sp) if sp else None
    if parent is None: log.err('parent class missing', name, s['parent']); return
    bp = None
    if EAL.does_asset_exist(path):
        bp = unreal.load_asset(path)
        BEL.reparent_blueprint(bp, parent)   # no-op if unchanged; Blueprint.parent_class isn't script-visible here
        hl = SDS.k2_gather_subobject_data_for_blueprint(bp)
        def f(fn, d):
            g = getattr(SD, fn, None)
            return bool(g(d)) if g else False
        mine = [h for h in hl[1:] if not f('is_inherited_component', SD.get_data(h)) and not f('is_root_component', SD.get_data(h))
                and not f('is_default_scene_root', SD.get_data(h))]
        n = SDS.delete_subobjects(hl[0], mine, bp) if mine else 0
        log('reusing existing', name, 'removed own comps', n, 'of', len(mine))
    else:
        bp = BEL.create_blueprint_asset_with_parent(path, parent)
    if bp is None: log.err('create failed', name); return
    BEL.compile_blueprint(bp)
    hs = handles_by_name(bp)
    roots = [k for k, (h, d) in hs.items() if getattr(SD, 'is_root_component', lambda d: False)(d)]
    if 'Root' not in hs and roots: hs['Root'] = hs[roots[0]]
    if vanilla: reset_from_vanilla(bp, path, vanilla, log, name)
    # inherited component overrides
    for o in s['inherited_overrides']:
        var = o['key']['SCSVariableName']
        if var not in hs: log.warn('inherited comp not in Enhanced parent', name, var); continue
        obj = SD.get_object_for_blueprint(hs[var][1], bp)
        if not ours(obj, path):
            log.err('override would edit a non-mod object, skipped', name, var, obj.get_path_name() if obj else None); continue
        apply_props(obj, o['props'] or {}, log, f'{name}.{var}')
    # components the mod added
    added = 0
    pending = [c for c in s['components'] if not (c['var'] == 'DefaultSceneRoot' and c['class'].endswith(".SceneComponent'"))]
    lower = {k.lower(): k for k in hs}
    for c in list(pending):
        k = lower.get(c['var'].lower())
        if k and k != 'root':
            obj = SD.get_object_for_blueprint(hs[k][1], bp)
            if ours(obj, path):
                apply_props(obj, c['props'], log, f'{name}.{k}(was {c["var"]})'); pending.remove(c)
                log('legacy comp mapped onto inherited', name, c['var'], '->', k)
            else: log.err('inherited comp not overridable', name, k)
    for c in pending:
        cls = load_class(c['class'])
        if cls is None: log.err('component class missing', name, c['var'], c['class']); continue
        par = c['parent'] or 'Root'
        if par not in hs: log.warn('attach parent missing, using root', name, c['var'], par); par = None
        root_h = hs[par][0] if par else SDS.k2_gather_subobject_data_for_blueprint(bp)[0]
        h, why = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root_h, new_class=cls, blueprint_context=bp))
        if not SD.is_handle_valid(h): log.err('add component failed', name, c['var'], str(why)); continue
        SDS.rename_subobject_member_variable(bp, h, c['var'])
        obj = SD.get_object_for_blueprint(SD.get_data(h), bp)
        if not ours(obj, path): log.err('new component object not ours', name, c['var']); continue
        if c.get('socket') and c['socket'] != 'None': log.warn('socket not applied', name, c['var'], c['socket'])
        apply_props(obj, c['props'], log, f'{name}.{c["var"]}')
        hs[c['var']] = (h, SD.get_data(h)); added += 1
    if STAGE == '3b':
        set_secondary(bp, path, name, not name.endswith('_Bed'), log)
        copy_inventory(bp, path, name, log)
    ok = BEL.compile_blueprint(bp)
    set_cdo(bp, s['cdo'], log, name)
    ok2 = BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    tid = cdo.get_editor_property('template_id')
    (log if ok and ok2 and tid == s['cdo'].get('TemplateId') else log.err)(
        'built', name, 'parent', parent.get_name(), 'added comps', added, 'compiled', ok, ok2, 'TemplateId', tid)
    if STAGE != '3b' and [f for f in s['functions'] if f not in ('UserConstructionScript',) and not f.startswith('ExecuteUbergraph')]:
        log.warn('legacy graph logic NOT rebuilt here', name, s['functions'])
    EAL.save_loaded_asset(bp)

# Fix round 4 (2026-12-01, game log: "CraftingGUIBase::SetInteractingActor::CenterPanel requested invalid row 'None'"):
# the storage GUI asks the actor which centre panel to show via InteractableInterface.ClientGetCraftingGUICenterPanel.
# BP_PlaceableItemContainer overrides it -> 'ChestInventory'; the bedroll/respawn classes return None (empty tent side).
# add_function_override works (add_function_graph only makes a renamed copy). Any other listed UI function whose
# return differs from the vanilla container gets the container's value too.
UI_FUNCS = ('ClientGetCraftingGUICenterPanel', 'InteractableGetUIModuleName')
CONTAINER = PL + 'BP_PlaceableItemContainer'

def call_ui(cls, fn, log):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(cls, unreal.Vector(9000, 9000, 0))
    out = 'n/a'
    for args in ((None,), ()):
        try: out = a.call_method(fn, args); break
        except Exception as ex: out = 'err ' + str(ex)[:80]
    eas.destroy_actor(a); return out

def add_ui_overrides(b, base, log):
    want = {fn: call_ui(unreal.load_asset(CONTAINER).generated_class(), fn, log) for fn in UI_FUNCS}
    for fn, v in want.items():
        have = call_ui(b.generated_class(), fn, log)
        log('ui func', base.split('/')[-1], fn, 'container', repr(v), 'ours', repr(have))
        if str(have) == str(v) or str(v).startswith('err') or v == 'n/a': continue
        g = BEL.find_graph(b, fn) or BEL.add_function_override(b, fn)
        if not g: log.err('override failed', base, fn); continue
        ge = unreal.BlueprintGraphEditor.get_graph_editor(g)
        nodes = ge.list_all_nodes()
        entry = [n for n in nodes if n.get_class().get_name() == 'K2Node_FunctionEntry'][0]
        res = [n for n in nodes if n.get_class().get_name() == 'K2Node_FunctionResult']
        res = res[0] if res else ge.add_return_node()
        entry.find_then_pin().try_create_connection(res.find_execute_pin())
        rv = res.find_input_pin('ReturnValue')
        if not rv or not rv.set_pin_value(str(v)): log.err('return value not set', base, fn, str(v)); continue
    BEL.compile_blueprint(b)
    for fn, v in want.items():
        got = call_ui(b.generated_class(), fn, log)
        (log if str(got) == str(v) else log.err)('ui func after', base.split('/')[-1], fn, repr(got), 'want', repr(v))

def build_bases(log):
    tent = PL + 'BP_PL_SurvivalistTent'
    for par, base in BASES.items():
        if EAL.does_asset_exist(base):   # never delete+recreate (crashed the ModController save)
            b = unreal.load_asset(base); log('shelter base exists, reused', base)
        else:
            b = EAL.duplicate_asset(tent, base)
            if not b: log.err('duplicate failed', base); continue
        BEL.reparent_blueprint(b, EAL.load_blueprint_class(par))
        BEL.compile_blueprint(b)
        reset_from_vanilla(b, base, par, log, base.split('/')[-1])
        add_ui_overrides(b, base, log)
        ok = BEL.compile_blueprint(b)
        (log if ok else log.err)('shelter base', base, 'on', par.split('/')[-1], 'compiled', ok)
        EAL.save_loaded_asset(b)

def stage(log):
    if EAL.does_directory_exist(MOD + '/_scratch'): log('deleted scratch', EAL.delete_directory(MOD + '/_scratch'))
    if STAGE == '3b': build_bases(log)
    for n in TARGETS:
        try: build(n, log)
        except Exception:
            import traceback; log.err('exception', n, traceback.format_exc())
    if STAGE == '3b':
        for n in TARGETS:
            got = call_ui(unreal.load_asset(f'{MOD}/{n}').generated_class(), UI_FUNCS[0], log)
            (log if str(got) == 'ChestInventory' else log.err)('child centre panel', n, repr(got))

run('stage' + STAGE, stage)
