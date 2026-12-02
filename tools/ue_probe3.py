import unreal
out=open('Z:/mnt/moddrive/projects/EarlyGameTeePees/ue_probe3.log','w')
for cls in ['BlueprintGraphEditor','BlueprintGraphPinLibrary']:
    c=getattr(unreal,cls)
    for m in sorted(dir(c)):
        if m.startswith('_'): continue
        f=getattr(c,m)
        d=(getattr(f,'__doc__','') or '').strip().split('\n')
        out.write(f'{cls}.{m}: '+' | '.join(x.strip() for x in d[:6])[:600]+'\n')
for m in ['create_blueprint_asset_with_parent','add_function_override','reparent_blueprint','compile_blueprint','find_graph','find_event_graph']:
    out.write('BEL.'+m+': '+(getattr(unreal.BlueprintEditorLibrary,m).__doc__ or '').strip().replace('\n',' | ')[:700]+'\n')
for m in ['add_new_subobject','k2_gather_subobject_data_for_blueprint','attach_subobject','rename_subobject_member_variable']:
    out.write('SDS.'+m+': '+(getattr(unreal.SubobjectDataSubsystem,m).__doc__ or '').strip().replace('\n',' | ')[:700]+'\n')
out.write('MC.merge: '+(unreal.ModController.merge_data_tables.__doc__ or '').replace('\n',' | ')[:600]+'\n')
out.close()
