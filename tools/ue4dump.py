#!/usr/bin/env python3
"""Dump Legacy Conan Exiles (UE4, Funcom "511" = real 510 layout) cooked .uasset/.uexp to JSON.

Usage: ue4dump.py <file.uasset> [out.json]
Reads name/import/export tables and every export's tagged properties. DataTables also get their rows.
Unknown or unparsed values are kept as {"_raw": hex} so nothing is silently dropped.
"""
import json, struct, sys, os

class R:
    def __init__(s, b, o=0): s.b, s.o = b, o
    def i8(s): v = struct.unpack_from('<b', s.b, s.o)[0]; s.o += 1; return v
    def u8(s): v = s.b[s.o]; s.o += 1; return v
    def i32(s): v = struct.unpack_from('<i', s.b, s.o)[0]; s.o += 4; return v
    def u32(s): v = struct.unpack_from('<I', s.b, s.o)[0]; s.o += 4; return v
    def i64(s): v = struct.unpack_from('<q', s.b, s.o)[0]; s.o += 8; return v
    def f32(s): v = struct.unpack_from('<f', s.b, s.o)[0]; s.o += 4; return round(v, 5)
    def raw(s, n): v = bytes(s.b[s.o:s.o + n]); s.o += n; return v
    def fstr(s):
        n = s.i32()
        if n == 0: return ''
        if n < 0: v = s.raw(-2 * n).decode('utf-16-le'); return v.rstrip('\x00')
        return s.raw(n).decode('latin1').rstrip('\x00')

class Pkg:
    def __init__(s, path):
        s.path = path
        h = open(path, 'rb').read()
        ue = path[:-7] + '.uexp'
        s.exp = open(ue, 'rb').read() if os.path.exists(ue) else b''
        r = R(h)
        assert r.u32() == 0x9E2A83C1
        s.legacy = r.i32(); r.i32(); s.ver = r.i32(); s.lic = r.i32()
        ncv = r.i32(); r.o += ncv * 20
        s.header_size = r.i32(); r.fstr(); r.u32()
        nc, no = r.i32(), r.i32()
        r.i32(); r.i32()
        ec, eo = r.i32(), r.i32()
        ic, io = r.i32(), r.i32()
        rn = R(h, no); s.names = []
        for _ in range(nc):
            s.names.append(rn.fstr()); rn.o += 4
        ri = R(h, io); s.imports = []
        for _ in range(ic):
            cp = s.fname(ri); cn = s.fname(ri); outer = ri.i32(); on = s.fname(ri)
            s.imports.append(dict(class_package=cp, class_name=cn, outer=outer, name=on))
        re_ = R(h, eo); s.exports = []
        for _ in range(ec):
            cls, sup, tmpl, outer = re_.i32(), re_.i32(), re_.i32(), re_.i32()
            name = s.fname(re_); flags = re_.u32(); size = re_.i32(); off = re_.i32()
            re_.o += 12 + 16 + 4 + 4 + 4 + 20
            s.exports.append(dict(cls=cls, sup=sup, tmpl=tmpl, outer=outer, name=name, flags=flags, size=size, off=off))

    def fname(s, r):
        i, n = r.i32(), r.i32()
        base = s.names[i] if 0 <= i < len(s.names) else f'?name{i}'
        return base if n == 0 else f'{base}_{n - 1}'

    def ref(s, i):
        if i == 0: return None
        if i < 0:
            im = s.imports[-i - 1]
            return s.full_import(-i - 1)
        return 'export:' + s.exports[i - 1]['name']

    def full_import(s, k):
        im = s.imports[k]; parts = [im['name']]; o = im['outer']
        while o < 0:
            parts.append(s.imports[-o - 1]['name']); o = s.imports[-o - 1]['outer']
        return f"{im['class_name']}'{'.'.join(reversed(parts))}'"

    # ---- tagged properties ----
    def props(s, r, end):
        out = []
        while r.o < end:
            name = s.fname(r)
            if name == 'None': break
            typ = s.fname(r); size = r.i32(); idx = r.i32()
            extra = {}
            if typ == 'StructProperty': extra['struct'] = s.fname(r); r.raw(16)
            elif typ == 'BoolProperty': extra['bool'] = r.u8()
            elif typ in ('ByteProperty', 'EnumProperty'): extra['enum'] = s.fname(r)
            elif typ in ('ArrayProperty', 'SetProperty'): extra['inner'] = s.fname(r)
            elif typ == 'MapProperty': extra['key'] = s.fname(r); extra['val'] = s.fname(r)
            if r.u8(): r.raw(16)
            start = r.o
            try:
                val = s.value(r, typ, size, extra)
            except Exception as e:
                val = {'_err': str(e)}
            r.o = start + size
            item = {'name': name, 'type': typ, 'value': val}
            if idx: item['index'] = idx
            if 'struct' in extra: item['struct'] = extra['struct']
            out.append(item)
        return out

    def struct_val(s, r, sname, end):
        if sname in ('Vector', 'Rotator'): return [r.f32(), r.f32(), r.f32()]
        if sname == 'Vector2D': return [r.f32(), r.f32()]
        if sname in ('Quat', 'LinearColor', 'Vector4'): return [r.f32() for _ in range(4)]
        if sname == 'Color': return list(r.raw(4))
        if sname == 'Guid': return r.raw(16).hex()
        if sname == 'IntPoint': return [r.i32(), r.i32()]
        if sname in ('SoftObjectPath', 'SoftClassPath', 'StringAssetReference'): return r.fstr()
        if sname == 'Box': v = [r.f32() for _ in range(6)]; r.u8(); return v
        if sname == 'GameplayTagContainer': return [s.fname(r) for _ in range(r.i32())]
        # Funcom cooks FBodyInstance natively (not tagged); its first field is the collision profile FName.
        if sname == 'BodyInstance': return {'CollisionProfileName': s.fname(r), '_native': True}
        if sname == 'GameplayTag': return s.fname(r)
        return s.props(r, end)

    def text(s, r):
        flags = r.u32(); ht = r.i8()
        if ht == -1:
            has = r.i32()
            return r.fstr() if has else ''
        if ht == 0:
            ns = r.fstr(); key = r.fstr(); src = r.fstr()
            return {'ns': ns, 'key': key, 'text': src}
        return {'_text_history': ht}

    def value(s, r, typ, size, extra):
        end = r.o + size
        if typ == 'BoolProperty': return bool(extra['bool'])
        if typ == 'IntProperty': return r.i32()
        if typ == 'UInt32Property': return r.u32()
        if typ == 'Int64Property': return r.i64()
        if typ == 'FloatProperty': return r.f32()
        if typ == 'NameProperty': return s.fname(r)
        if typ == 'StrProperty': return r.fstr()
        if typ == 'TextProperty': return s.text(r)
        if typ in ('ObjectProperty', 'ClassProperty', 'InterfaceProperty', 'WeakObjectProperty', 'LazyObjectProperty'):
            return s.ref(r.i32())
        if typ in ('SoftObjectProperty', 'AssetObjectProperty', 'SoftClassProperty'): return r.fstr()
        if typ == 'ByteProperty':
            return r.u8() if size == 1 else s.fname(r)
        if typ == 'EnumProperty': return s.fname(r)
        if typ == 'StructProperty': return s.struct_val(r, extra['struct'], end)
        if typ in ('ArrayProperty', 'SetProperty'):
            if typ == 'SetProperty': r.i32()
            n = r.i32(); inner = extra['inner']; items = []
            if inner == 'StructProperty':
                s.fname(r); s.fname(r); r.i32(); r.i32(); sn = s.fname(r); r.raw(16); r.u8()
                for _ in range(n): items.append(s.struct_val(r, sn, end))
                return {'struct': sn, 'items': items}
            for _ in range(n):
                if inner == 'BoolProperty': items.append(bool(r.u8()))
                elif inner == 'ByteProperty': items.append(r.u8())
                else: items.append(s.value(r, inner, end - r.o, {}))
            return items
        if typ == 'MapProperty':
            r.i32(); n = r.i32(); kt, vt = extra['key'], extra['val']; items = []
            for _ in range(n):
                k = s.struct_val(r, '?', end) if kt == 'StructProperty' else s.value(r, kt, end - r.o, {})
                v = s.props(r, end) if vt == 'StructProperty' else s.value(r, vt, end - r.o, {})
                items.append([k, v])
            return items
        return {'_raw': r.raw(min(size, 64)).hex()}

    def dump(s):
        out = {'file': os.path.basename(s.path), 'imports': [s.full_import(i) for i in range(len(s.imports))], 'exports': []}
        for e in s.exports:
            d = {'name': e['name'], 'class': s.ref(e['cls']), 'super': s.ref(e['sup']), 'outer': s.ref(e['outer']),
                 'template': s.ref(e['tmpl'])}
            if s.exp and e['size'] > 0:
                start = e['off'] - s.header_size; end = start + e['size']
                r = R(s.exp, start)
                try:
                    d['props'] = s.props(r, end)
                    if 'DataTable' in (d['class'] or ''):
                        r.o += 4  # object guid flag
                        rows = []
                        for _ in range(r.i32()):
                            rows.append({'row': s.fname(r), 'props': s.props(r, end)})
                        d['rows'] = rows
                    d['tail_bytes'] = end - r.o
                except Exception as ex:
                    d['parse_error'] = f'{ex} at {r.o - start}/{e["size"]}'
            out['exports'].append(d)
        return out

if __name__ == '__main__':
    p = Pkg(sys.argv[1]); j = json.dumps(p.dump(), indent=1, ensure_ascii=False)
    if len(sys.argv) > 2: open(sys.argv[2], 'w').write(j)
    else: print(j)
