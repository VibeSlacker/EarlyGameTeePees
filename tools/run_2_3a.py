# Runs stage 3a then stage 2 in one editor session (each writes its own logs/<stage>.result.log).
# 3a first: a crash while saving the ModController (stage 2) must not lose the Blueprint work.
for s in ('stage3_blueprints.py', 'stage2_data.py'):
    p = 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools/' + s
    exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), {'__name__': '__main__'})
