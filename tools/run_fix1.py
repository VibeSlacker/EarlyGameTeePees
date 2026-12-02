# 2026-11-30 fix round 1: rebuild stage 3b (shelter bases reset to vanilla), then probe storage, then re-probe placement.
for s, g in (('stage3_blueprints.py', {'STAGE': '3b'}), ('probe_storage.py', {}), ('probe_fix.py', {})):
    p = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools/' + s
    g = dict(g, __name__='__main__')
    try: exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    except Exception:
        import traceback, unreal; unreal.log_error('[TEEPEE] runner ' + s + ' ' + traceback.format_exc())
