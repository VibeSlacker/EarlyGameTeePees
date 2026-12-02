for s in ('probe_container.py', 'probe_camera.py'):
    p = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools/' + s
    try: exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), {'__name__': '__main__'})
    except Exception:
        import traceback, unreal; unreal.log_error('[TEEPEE] runner ' + s + ' ' + traceback.format_exc())
