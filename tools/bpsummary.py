#!/usr/bin/env python3
"""Summarize a ue4dump.py Blueprint JSON: parent, SCS components (with mesh/transform/material overrides),
inherited-component overrides, CDO property overrides, and function/graph names.
Usage: bpsummary.py <BP.json> [--json out.json]"""
import json, sys

KEEP = {'StaticMesh', 'RelativeLocation', 'RelativeRotation', 'RelativeScale3D', 'OverrideMaterials', 'Intensity',
        'LightColor', 'AttenuationRadius', 'SourceRadius', 'Template', 'BoxExtent', 'SphereRadius', 'bHiddenInGame',
        'bVisible', 'CastShadow', 'Mobility', 'IntensityUnits', 'bUseInverseSquaredFalloff', 'LightFalloffExponent',
        'SkeletalMesh', 'AnimClass', 'BodyInstance', 'bGenerateOverlapEvents', 'CollisionProfileName', 'ChildActorClass',
        'Sprite', 'Text', 'bAutoActivate', 'SoundClass', 'Sound', 'AttachSocketName'}

def pv(props):
    return {p['name'] + (f"[{p['index']}]" if p.get('index') else ''): p['value'] for p in props or []}

def summarize(j):
    ex = {e['name']: e for e in j['exports']}
    out = {'file': j['file']}
    for e in j['exports']:
        if e['class'] and 'BlueprintGeneratedClass' in e['class']:
            out['class'] = e['name']; out['parent'] = e['super']
    cdo = next((e for e in j['exports'] if e['name'].startswith('Default__')), None)
    if cdo:
        out['cdo'] = {k: v for k, v in pv(cdo.get('props')).items()}
    comps = []
    for e in j['exports']:
        if e['class'] and e['class'].endswith(".SCS_Node'"):
            p = pv(e.get('props'))
            tmpl = (p.get('ComponentTemplate') or '').replace('export:', '')
            t = ex.get(tmpl)
            tp = pv(t.get('props')) if t else {}
            comps.append({'var': p.get('InternalVariableName'), 'class': (p.get('ComponentClass') or t and t['class']),
                          'parent': p.get('ParentComponentOrVariableName'), 'parent_native': p.get('bIsParentComponentNative'),
                          'socket': p.get('AttachToName'),
                          'props': {k: v for k, v in tp.items() if k.split('[')[0] in KEEP}})
    out['components'] = comps
    inh = []
    for e in j['exports']:
        if e['class'] and 'InheritableComponentHandler' in e['class']:
            for rec in (pv(e.get('props')).get('Records') or {}).get('items', []):
                r = pv(rec)
                t = ex.get((r.get('ComponentTemplate') or '').replace('export:', ''))
                key = r.get('ComponentKey')
                inh.append({'key': pv(key) if isinstance(key, list) else key,
                            'template': t and t['name'], 'class': t and t['class'],
                            'props': {k: v for k, v in pv(t.get('props')).items()} if t else None})
    out['inherited_overrides'] = inh
    out['functions'] = sorted({e['name'] for e in j['exports'] if e['class'] and e['class'].endswith(".Function'")})
    out['variables'] = sorted({e['name'] for e in j['exports'] if e['class'] and e['class'].endswith("Property'") and e['outer'] and e['outer'].replace('export:', '') == out.get('class')})
    return out

if __name__ == '__main__':
    s = summarize(json.load(open(sys.argv[1])))
    if '--json' in sys.argv: open(sys.argv[sys.argv.index('--json') + 1], 'w').write(json.dumps(s, indent=1))
    else: print(json.dumps(s, indent=1)[:int(sys.argv[2]) if len(sys.argv) > 2 else None])
