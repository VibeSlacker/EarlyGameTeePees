# Read-only 2026-11-30: does the teepee shell block the camera? (In game the camera stays outside the tent.)
# Spawns a bed teepee, logs the shell's channel responses, and sweeps Camera/Visibility traces from inside outward.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
import math
def stage(log):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for bpn in ('BP_PL_Small_TeePee_Bed', 'BP_PL_Med_TeePee_01'):
        cls = unreal.load_asset(f'{MOD}/{bpn}').generated_class()
        act = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
        shells = [c for c in act.get_components_by_class(unreal.StaticMeshComponent)
                  if c.get_editor_property('static_mesh') and 'TeePee' in c.get_editor_property('static_mesh').get_name()]
        for c in shells:
            m = c.get_editor_property('static_mesh')
            resp = {}
            for ch in ('ECC_CAMERA', 'ECC_VISIBILITY', 'ECC_PAWN'):
                try: resp[ch] = str(c.get_collision_response_to_channel(getattr(unreal.CollisionChannel, ch)))
                except Exception as ex: resp[ch] = 'err ' + str(ex)[:60]
            bs = m.get_editor_property('body_setup')
            log(bpn, 'shell', c.get_name(), m.get_name(), 'profile', c.get_collision_profile_name(), 'enabled', c.get_collision_enabled(),
                'ctf', bs.get_editor_property('collision_trace_flag'), 'ccm', m.get_editor_property('complex_collision_mesh'), resp)
        loc = act.get_actor_location()
        for tq_name in ('TRACE_TYPE_QUERY2', 'TRACE_TYPE_QUERY1'):   # 2 = Camera, 1 = Visibility (default mapping)
            tq = getattr(unreal.TraceTypeQuery, tq_name)
            for complex_ in (False, True):
                hits = []
                for deg in range(0, 360, 45):
                    s = unreal.Vector(loc.x + 20, loc.y + 60, 150)
                    e = unreal.Vector(s.x + 600 * math.cos(math.radians(deg)), s.y + 600 * math.sin(math.radians(deg)), 150)
                    r = unreal.SystemLibrary.sphere_trace_single(world, s, e, 12.0, tq, complex_, [], unreal.DrawDebugTrace.NONE, True)
                    hit = r[0] if isinstance(r, tuple) else r
                    try:
                        t = hit.to_tuple(); blocked = t[0]; comp = t[10] if len(t) > 10 else None
                        hits.append(f"{deg}:{('HIT ' + (comp.get_name()[:16] if comp else '?')) if blocked else 'miss'}")
                    except Exception as ex:
                        hits.append(f'{deg}:{str(r)[:40]}')
                log(bpn, tq_name, 'complex' if complex_ else 'simple', hits)
        eas.destroy_actor(act)
run('probe_camera', stage)
