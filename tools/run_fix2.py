# 2026-11-30 fix round 2: shell collision (door gap) + spawn-flag/inventory rebuild of the 9 shelter teepees.
for s, g in (('stage_collision.py', {}), ('stage3_blueprints.py', {'STAGE': '3b'})):
    p = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools/' + s
    g = dict(g, __name__='__main__')
    try: exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    except Exception:
        import traceback, unreal; unreal.log_error('[TEEPEE] runner ' + s + ' ' + traceback.format_exc())
