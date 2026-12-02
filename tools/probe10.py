# Read-only 2026-12-01 (probe 10): our tent_small_2_606 / roof / Large_1 MIs vs legacy: parent master, scalar/vector/texture params, texture sRGB/compression.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
def stage(log):
    for p in ('Small/tent_small_2_606', 'Small/tent_small_roof_2_606', 'Large/tent_Large_1_606'):
        mi = unreal.load_asset(f'{MOD}/{p}')
        log('MI', p, 'parent', mi.get_editor_property('parent').get_path_name() if mi.get_editor_property('parent') else None)
        log('  scalars', {str(x.get_editor_property('parameter_info').get_editor_property('name')): x.get_editor_property('parameter_value') for x in mi.get_editor_property('scalar_parameter_values')})
        log('  vectors', {str(x.get_editor_property('parameter_info').get_editor_property('name')): str(x.get_editor_property('parameter_value')) for x in mi.get_editor_property('vector_parameter_values')})
        for x in mi.get_editor_property('texture_parameter_values'):
            t = x.get_editor_property('parameter_value')
            log('  tex', str(x.get_editor_property('parameter_info').get_editor_property('name')), t.get_path_name() if t else None,
                'srgb', t.get_editor_property('srgb') if t else None, 'comp', t.get_editor_property('compression_settings') if t else None)
    mi = unreal.load_asset('/Game/Items/Placeables/Materials/MI_tent_small_1')
    log('VANILLA MI_tent_small_1 parent', mi.get_editor_property('parent').get_path_name())
    log('  scalars', {str(x.get_editor_property('parameter_info').get_editor_property('name')): x.get_editor_property('parameter_value') for x in mi.get_editor_property('scalar_parameter_values')})
    for x in mi.get_editor_property('texture_parameter_values'):
        t = x.get_editor_property('parameter_value'); log('  tex', str(x.get_editor_property('parameter_info').get_editor_property('name')), t.get_path_name() if t else None)
run('probe10', stage)
