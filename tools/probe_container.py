# Read-only 2026-11-30: what does BP_PlaceableItemContainer's EventGraph do at start-up (storage flashes open then closes
# on our teepees)? Dumps graph-editor API, every node (class, title, function/variable refs, pins) and the inventory
# component's callable methods.
import sys; sys.path.insert(0, 'Z:/mnt/moddrive/projects/EarlyGameTeePees/tools')
import importlib, build_common; importlib.reload(build_common)
from build_common import *
BEL = unreal.BlueprintEditorLibrary
def tryget(o, names):
    out = {}
    for n in names:
        try: v = o.get_editor_property(n); out[n] = str(v)[:160]
        except Exception: pass
    return out
def stage(log):
    bp = unreal.load_asset('/Game/Systems/Building/Placeables/BP_PlaceableItemContainer')
    g = BEL.find_graph(bp, 'EventGraph'); ge = unreal.BlueprintGraphEditor.get_graph_editor(g)
    log('graph editor api', [a for a in dir(ge) if not a.startswith('_')])
    nodes = ge.list_all_nodes()
    if nodes: log('node api', [a for a in dir(nodes[0]) if not a.startswith('_')])
    for n in nodes:
        info = tryget(n, ['function_reference', 'variable_reference', 'event_reference', 'custom_function_name',
                          'node_comment', 'delegate_reference', 'target_type', 'struct_type', 'data_table', 'macro_graph_reference'])
        title = ''
        for fn in ('get_node_title', 'k2_get_node_title', 'get_title'):
            try: title = str(getattr(n, fn)()); break
            except Exception: pass
        pins = ''
        for fn in ('get_pins', 'list_pins'):
            try: pins = [str(p)[:60] for p in getattr(n, fn)()]; break
            except Exception: pass
        for fn in ('list_pins', 'get_node_pins', 'list_node_pins'):
            if hasattr(ge, fn):
                try: pins = [str(p)[:80] for p in getattr(ge, fn)(n)]; break
                except Exception: pass
        log('node', n.get_class().get_name(), n.get_name(), title, info, pins)
    inv = unreal.ItemInventoryReplicateToAll if hasattr(unreal, 'ItemInventoryReplicateToAll') else None
    if inv:
        log('inventory methods', [a for a in dir(inv) if not a.startswith('_') and any(s in a for s in ('size', 'slot', 'max', 'init', 'owner', 'set_', 'capacity', 'resize', 'open', 'container'))])
run('probe_container', stage)
