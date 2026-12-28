"""Escritor GLB mínimo (glTF 2.0) con jerarquía de componentes, PBR, clearcoat y texturas embebidas."""
import json, struct, io, os, numpy as np
from surf import cat


def col(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.; return list(np.round(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 5))


class Scene:
    def __init__(s, mats, textures, name): s.parts, s.inst, s.mats, s.tex, s.name = {}, [], mats, textures, name; s.bake = None

    def add(s, comp, mat, mesh):
        if mesh is None or not len(mesh.f): return
        s.parts.setdefault(comp, {}).setdefault(mat, []).append(mesh)

    def both(s, comp, mat, mesh):
        """Pieza derecha (y>0) + espejo izquierdo (nombre con sufijo _R/_L)."""
        s.add(comp + '_R', mat, mesh); s.add(comp + '_L', mat, mesh.mirror())

    def instance(s, comp, src, M, t): s.inst.append((comp, src, np.asarray(M, float), np.asarray(t, float)))

    def tris(s): 
        c = {k: sum(len(m.f) for L in d.values() for m in L) for k, d in s.parts.items()}
        return sum(c.values()) + sum(c[i[1]] for i in s.inst)

    def stats(s): return sorted(((sum(len(m.f) for L in d.values() for m in L), k) for k, d in s.parts.items()), reverse=True)

    def write(s, path, extras=None):
        # construcción (x atrás, y lateral, z arriba) -> glTF (Y arriba, frente = +Z)
        A = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], float)
        B = bytearray(); views, acc, meshes, nodes = [], [], [], []; used = {}; J = {}
        def buf(b, target=None):
            while len(B) % 4: B.append(0)
            v = dict(buffer=0, byteOffset=len(B), byteLength=len(b)); B.extend(b)
            if target: v['target'] = target
            views.append(v); return len(views) - 1
        def ac(a, typ, ct, target, mm=False):
            d = dict(bufferView=buf(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
            if mm: d['min'] = [float(x) for x in a.min(0)]; d['max'] = [float(x) for x in a.max(0)]
            acc.append(d); return len(acc) - 1
        midx = {}; G_ = {(c, k): cat(L) for c, d in s.parts.items() for k, L in d.items()}; light = {}
        if s.bake:
            import bake; light = bake.bake(G_, s.inst, s.bake, out=os.path.join(os.path.dirname(path), 'shadow.png'))
        for comp, d in s.parts.items():
            pr = []
            for mat, L in d.items():
                m = G_[comp, mat]; v = (m.v @ A.T).astype('<f4'); n = m.n @ A.T; n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype('<f4')
                k = np.linalg.norm(n, axis=1) < .5; n[k] = [0, 1, 0]
                f = m.f; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
                at = dict(POSITION=ac(v, 'VEC3', 5126, 34962, True), NORMAL=ac(n, 'VEC3', 5126, 34962))
                if s.mats[mat].get('tex'): at['TEXCOORD_0'] = ac(((m.uv * s.mats[mat].get('uvs', 1.0)) if 'emissive' not in s.mats[mat]['tex'] else m.uv).astype('<f4'), 'VEC2', 5126, 34962)
                if (comp, mat) in light:
                    q = np.round(light[comp, mat] * 255).astype(np.uint8); at['COLOR_0'] = ac(np.stack([q, q, q, q * 0 + 255], 1), 'VEC4', 5121, 34962); acc[-1]['normalized'] = True
                ix = f.ravel().astype('<u2' if len(v) < 65535 else '<u4')
                pr.append(dict(attributes=at, indices=ac(ix, 'SCALAR', 5123 if len(v) < 65535 else 5125, 34963), material=used.setdefault(mat, len(used))))
            meshes.append(dict(name=comp, primitives=pr)); midx[comp] = len(meshes) - 1
        src = {i[1] for i in s.inst}
        for comp in s.parts:
            if comp not in src: nodes.append(dict(name=comp, mesh=midx[comp]))
        for comp, sr, M, t in s.inst:
            G = np.eye(4); G[:3, :3] = A @ M @ A.T; G[:3, 3] = A @ t; nodes.append(dict(name=comp, mesh=midx[sr], matrix=[float(x) for x in G.T.ravel()]))
        root = len(nodes); nodes.append(dict(name=s.name, children=list(range(root)), extras=extras or {}))
        mats, texs, imgs, ext = [], {}, [], set()
        def tx(k):
            if k not in texs:
                b = s.tex[k]; imgs.append(dict(bufferView=buf(b), mimeType='image/png' if b[:4] == b'\x89PNG' else 'image/jpeg', name=k)); texs[k] = len(texs)
            return texs[k]
        for mat in used:
            m = s.mats[mat]; p = dict(baseColorFactor=col(m['c']) + [m.get('a', 1.0)], metallicFactor=m.get('m', 0.0), roughnessFactor=m.get('r', .5)); o = dict(name=mat, pbrMetallicRoughness=p)
            t = m.get('tex', {})
            if 'base' in t: p['baseColorTexture'] = dict(index=tx(t['base']))
            if 'mr' in t: p['metallicRoughnessTexture'] = dict(index=tx(t['mr']))
            if 'normal' in t: o['normalTexture'] = dict(index=tx(t['normal']), scale=m.get('ns', 1.0))
            if 'emissive' in t: o['emissiveTexture'] = dict(index=tx(t['emissive']))
            if m.get('a', 1.0) < 1: o['alphaMode'] = 'BLEND'
            if m.get('ds'): o['doubleSided'] = True
            X = {}
            if 'e' in m:
                o['emissiveFactor'] = col(m['e'])
                if m.get('es', 1) != 1: X['KHR_materials_emissive_strength'] = dict(emissiveStrength=m['es'])
            if 'cc' in m: X['KHR_materials_clearcoat'] = dict(clearcoatFactor=m['cc'], clearcoatRoughnessFactor=m.get('ccr', .03), **(dict(clearcoatNormalTexture=dict(index=tx(t['cc']), scale=m.get('ccn', .05))) if 'cc' in t else {}))
            if X: o['extensions'] = X; ext |= set(X)
            mats.append(o)
        while len(B) % 4: B.append(0)
        J = dict(asset=dict(version='2.0', generator='juegos/tools/generator'), scene=0, scenes=[dict(nodes=[root], name=s.name)], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(B))])
        if imgs: J['images'] = imgs; J['samplers'] = [dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]; J['textures'] = [dict(source=i, sampler=0) for i in range(len(imgs))]
        if ext: J['extensionsUsed'] = sorted(ext)
        j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as h:
            h.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B))); h.write(struct.pack('<II', len(j), 0x4E4F534A)); h.write(j); h.write(struct.pack('<II', len(B), 0x004E4942)); h.write(bytes(B))
