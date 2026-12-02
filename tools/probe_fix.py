# Read-only probe for the 2026-11-30 in-game bugs (respawn teepees won't place, bedrolls float + extra mesh + no storage).
# Spawns each class into the editor world, dumps every component (inherited too): class, owner BP, world Z range,
# collision, mesh. Also lists component templates per Blueprint (inherited flag). Saves nothing.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
PL = '/Game/Systems/Building/Placeables/'
CLASSES = [PL + 'BP_PL_Bedroll_Clean', PL + 'BP_PL_RespawnPoint', PL + 'BP_PL_SurvivalistTent',
           MOD + '/BP_TeePee_ShelterBase_Bedroll', MOD + '/BP_TeePee_ShelterBase_Respawn',
           MOD + '/BP_PL_Small_TeePee_BR_01', MOD + '/BP_PL_Small_TeePee_Bed', MOD + '/BP_PL_Lodge_01']

def f3(v): return f'({v.x:.1f},{v.y:.1f},{v.z:.1f})'

def comp_line(c):
    cls = c.get_class().get_name()
    s = f'{c.get_name()[:34]:34} {cls[:30]:30}'
    try: s += f' wloc={f3(c.get_world_location())} rel={f3(c.get_editor_property("relative_location"))}'
    except Exception: pass
    if isinstance(c, unreal.PrimitiveComponent):
        try: s += f' prof={c.get_collision_profile_name()} en={c.get_collision_enabled()}'
        except Exception as ex: s += f' prof=? {ex}'
        try:
            o, e = c.get_editor_property('bounds').origin, c.get_editor_property('bounds').box_extent
            s += f' zmin={o.z - e.z:.1f} zmax={o.z + e.z:.1f}'
        except Exception:
            try:
                org, ext = unreal.SystemLibrary.get_component_bounds(c)[:2]; s += f' zmin={org.z - ext.z:.1f} zmax={org.z + ext.z:.1f}'
            except Exception: pass
        try: s += f' vis={c.is_visible()} hidGame={c.get_editor_property("hidden_in_game")}'
        except Exception: pass
    if isinstance(c, unreal.StaticMeshComponent):
        m = c.get_editor_property('static_mesh'); s += f' mesh={m.get_path_name() if m else None}'
    if isinstance(c, unreal.SkeletalMeshComponent):
        for p in ('skeletal_mesh_asset', 'skeletal_mesh'):
            try: m = c.get_editor_property(p); s += f' skmesh={m.get_path_name() if m else None}'; break
            except Exception: pass
        try: a = c.get_editor_property('anim_class'); s += f' anim={a.get_name() if a else None}'
        except Exception: pass
    if isinstance(c, unreal.BoxComponent):
        try: s += f' box={f3(c.get_editor_property("box_extent"))}'
        except Exception: pass
    return s

def stage(log):
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = ues.get_editor_world() if ues else None
    log('editor world', world.get_name() if world else None)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for p in CLASSES:
        try:
            bp = unreal.load_asset(p)
            if not bp: log.err('missing', p); continue
            log('=====', p.split('/')[-1])
            for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
                d = SD.get_data(h); o = SD.get_object_for_blueprint(d, bp)
                log('   tmpl', str(SD.get_variable_name(d))[:34], o.get_class().get_name() if o else '?',
                    'inh' if SD.is_inherited_component(d) else 'own', o.get_outer().get_name()[:50] if o else '')
            cls = bp.generated_class()
            cdo = unreal.get_default_object(cls)
            for a in ('is_container_lockable', 'stacks', 'template_id'):
                try: log('   cdo', a, cdo.get_editor_property(a))
                except Exception: pass
            if world and eas:
                act = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
                if not act: log.err('spawn failed', p); continue
                org, ext = act.get_actor_bounds(False); corg, cext = act.get_actor_bounds(True)
                log('   actor bounds all', f3(org), f3(ext), 'colliding', f3(corg), f3(cext))
                for c in act.get_components_by_class(unreal.ActorComponent):
                    log('   comp', comp_line(c))
                eas.destroy_actor(act)
        except Exception:
            import traceback; log.err('section', p, traceback.format_exc())

run('probe_fix', stage)
