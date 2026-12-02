import unreal, re
out = open('Z:/mnt/moddrive/projects/EarlyGameTeePees/ue_probe2.log', 'w')
def say(*a): out.write(' '.join(str(x) for x in a) + '\n'); out.flush()
pat = re.compile(r'(node|pin|link|connect|graph|paste|clipboard|t3d|import_text|spawn_.*node)', re.I)
for name in sorted(dir(unreal)):
    obj = getattr(unreal, name, None)
    if not isinstance(obj, type): continue
    if not re.search(r'(Library|Subsystem|Utilities|Utils|Helpers|Blueprint|Graph|K2|Kismet|Editor)', name): continue
    try:
        ms = [m for m in dir(obj) if not m.startswith('_') and pat.search(m)]
    except Exception:
        continue
    if ms: say(name, ms)
# pin struct / class?
for n in ['EdGraphPin', 'EdGraphPinReference', 'BlueprintPinReference', 'EdGraphPinType', 'K2NodeLibrary', 'BlueprintNodeLibrary',
          'EdGraphSchema_K2', 'BlueprintActionLibrary', 'BlueprintNodeSpawner']:
    o = getattr(unreal, n, None)
    say('CHK', n, None if o is None else [m for m in dir(o) if not m.startswith('_')][:80])
out.close()
