# Read-only 2026-11-30 (probe 5): why doesn't the player camera collide with the teepee? Boom class/props, anything
# camera-related on the placeable classes, and the shell's per-channel responses on our BP template.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SD = unreal.SubobjectDataBlueprintFunctionLibrary
PL = '/Game/Systems/Building/Placeables/'
KEYS = ('camera', 'cam_', 'spring', 'occlu', 'fade', 'ignore', 'probe', 'see_through', 'hide')

def props(o):
    out = {}
    for a in dir(o):
        if a.startswith('_') or not any(k in a.lower() for k in KEYS): continue
        try: out[a] = str(o.get_editor_property(a))[:100]
        except Exception: out[a] = '(method)'
    return out

def stage(log):
    bp = unreal.load_asset('/Game/Characters/BasePlayerChar')
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        o = SD.get_object_for_blueprint(SD.get_data(h), bp)
        if o and ('Arm' in o.get_name() or 'Camera' in o.get_class().get_name()):
            log('player comp', o.get_name(), o.get_class().get_name(), o.get_class().get_outer().get_name() if o.get_class().get_outer() else '', props(o))
    cdo = unreal.get_default_object(bp.generated_class())
    log('player cdo camera-ish', props(cdo))
    for p in (PL + 'BP_PL_SurvivalistTent', MOD + '/BP_PL_Small_TeePee_Bed', MOD + '/BP_PL_Med_TeePee_01', '/Game/Systems/Building/Placeables/BP_Master_Placeables'):
        b = unreal.load_asset(p)
        if not b: log.err('missing', p); continue
        c = unreal.get_default_object(b.generated_class())
        log('placeable cdo', p.split('/')[-1], c.get_class().get_name(), props(c))
        for h in SDS.k2_gather_subobject_data_for_blueprint(b):
            o = SD.get_object_for_blueprint(SD.get_data(h), b)
            if isinstance(o, unreal.StaticMeshComponent) and o.get_editor_property('static_mesh'):
                m = o.get_editor_property('static_mesh').get_name()
                if not any(w in m for w in ('TeePee', 'Tent', 'tent')) and o.get_name() not in ('StaticMesh_GEN_VARIABLE',): continue
                bi = o.get_editor_property('body_instance')
                r = {}
                for ch in [x for x in dir(unreal.CollisionChannel) if x.startswith('ECC_')]:
                    try: r[ch] = str(o.get_collision_response_to_channel(getattr(unreal.CollisionChannel, ch))).split('.')[-1][:9]
                    except Exception: pass
                try: ot = bi.get_editor_property('object_type')
                except Exception as ex: ot = 'n/a'
                try: ce = bi.get_editor_property('collision_enabled')
                except Exception as ex: ce = 'n/a'
                log('   shell tmpl', o.get_name(), m, 'profile', o.get_collision_profile_name(), 'objtype', ot, 'bi.enabled', ce,
                    'can_ever_affect_nav', o.get_editor_property('can_ever_affect_navigation'), props(o), r)
run('probe5', stage)
