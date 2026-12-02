# 2026-11-30 fix round 3: simple convex shell collision (camera) + inventory tag/loot class (storage), then stage 3b.
for s, g in (('stage_collision_convex.py', {}), ('stage3_blueprints.py', {'STAGE': '3b'})):
    p = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools/' + s
    g = dict(g, __name__='__main__')
    try: exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    except Exception:
        import traceback, unreal; unreal.log_error('[TEEPEE] runner ' + s + ' ' + traceback.format_exc())
