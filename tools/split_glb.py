#!/usr/bin/env python3
"""
ULGEN GLB modelini Gazebo/RViz icin 3 parcaya boler:
  base.dae  -> kaide (sabit)
  pan.dae   -> pan_basligi (Z ekseninde doner)
  tilt.dae  -> namlu_tilt grubu: namlu + ustundeki kamera (Y ekseninde doner)

Kullanim:  pip3 install trimesh
           python3 tools/split_glb.py model_src/ulgen_kamerali.glb meshes
Model degisirse bu scripti tekrar calistirmak yeterli.
Cikti olcegi: GLB'deki haliyle (metre). URDF'te ${s} ile buyutulur.
Dokulu (texture) parcalar icin meshes/ klasorune .jpg dosyasi da yazilir.
"""
import sys, json, collections
import numpy as np, trimesh

G2R = np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]], float)  # glTF Y-yukari -> ROS Z-yukari

# --- Ayarlar (mm, ROS ekseni: x ileri, y sol, z yukari) -----------------
PAN_ORIGIN  = np.array([0.0, 0.0, 35.0])    # pan_basligi dugumu
TILT_ORIGIN = np.array([15.0, 0.0, 70.0])   # namlu_tilt dugumu (muylu ekseni)
CAMERA_LENS = np.array([42.6, 4.0, 86.6])   # kamera buyuk lensinin on yuzu (model degisirse guncelle)
MUZZLE      = np.array([115.0, 0.0, 75.75]) # namlu ucu

def load(path):
    s = trimesh.load(path, force='scene')
    g = s.graph
    out = []
    for node in g.nodes_geometry:
        T, geom = g[node]
        p = [str(x) for x in g.transforms.shortest_path(g.base_frame, node)]
        m = s.geometry[geom].copy()
        m.apply_transform(G2R @ T)
        mat = getattr(m.visual, 'material', None)
        name = getattr(mat, 'name', None) or 'default'
        col = getattr(mat, 'baseColorFactor', None)
        col = np.array([180,180,180,255] if col is None else col, float)
        if col.max() <= 1.0: col *= 255
        tex = getattr(mat, 'baseColorTexture', None)
        uv = getattr(m.visual, 'uv', None)
        out.append(dict(node=str(node), path=p, mesh=m, mat=name, color=col.astype(np.uint8),
                        tex=tex if (tex is not None and uv is not None) else None,
                        uv=uv if tex is not None else None))
    return out

def group(p):
    if 'kaide' in p: return 'base'
    if 'namlu_tilt' in p: return 'tilt'
    if 'pan_basligi' in p: return 'pan'
    return 'drop'

def build_meshes(items, offset_m):
    """Duz renkli parcalari malzemeye gore birlestirir, dokulu parcalari ayri tutar."""
    by = collections.defaultdict(list); out = []
    for it in items:
        if it['tex'] is not None:
            m = it['mesh'].copy(); m.apply_translation(-offset_m)
            out.append(dict(mesh=m, name=it['mat'], color=it['color'], tex=it['tex'], uv=it['uv']))
        else:
            by[(it['mat'], tuple(it['color']))].append(it['mesh'])
    for (name, col), ms in by.items():
        m = trimesh.util.concatenate(ms); m.apply_translation(-offset_m)
        out.append(dict(mesh=m, name=name, color=np.array(col), tex=None, uv=None))
    return out

def _f(a, fmt):
    return ' '.join(fmt % x for x in np.asarray(a).ravel())

def export_dae(parts, fname, prefix):
    """Kucuk, bagimsiz COLLADA 1.4 yazici (Gazebo 11 ve RViz ile uyumlu, duz golgeleme)."""
    import os
    imgs, eff, mats, geos, nodes = [], [], [], [], []
    for i, p in enumerate(parts):
        m = p['mesh']; v = m.vertices; f = m.faces; n = m.face_normals
        c = np.asarray(p['color'], float)[:4] / 255.0
        if p['tex'] is not None:
            img_name = f"{prefix}_{p['name']}.jpg"
            p['tex'].convert('RGB').save(os.path.join(os.path.dirname(fname), img_name), quality=90)
            imgs.append(f'<image id="img{i}" name="img{i}"><init_from>{img_name}</init_from></image>')
            diffuse = f'<texture texture="s{i}" texcoord="UVSET0"/>'
            params = (f'<newparam sid="f{i}"><surface type="2D"><init_from>img{i}</init_from></surface></newparam>'
                      f'<newparam sid="s{i}"><sampler2D><source>f{i}</source></sampler2D></newparam>')
        else:
            diffuse = f'<color>{_f(c, "%.4f")}</color>'
            params = ''
        amb = _f(np.r_[c[:3]*0.6, 1.0], '%.4f')
        eff.append(f'<effect id="e{i}"><profile_COMMON>{params}<technique sid="common"><lambert>'
                   f'<ambient><color>{amb}</color></ambient><diffuse>{diffuse}</diffuse>'
                   f'</lambert></technique></profile_COMMON></effect>')
        mats.append(f'<material id="m{i}" name="{p["name"]}_{i}"><instance_effect url="#e{i}"/></material>')
        srcs = (f'<source id="g{i}p"><float_array id="g{i}pa" count="{v.size}">{_f(v, "%.6g")}</float_array><technique_common>'
                f'<accessor source="#g{i}pa" count="{len(v)}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>'
                f'<source id="g{i}n"><float_array id="g{i}na" count="{n.size}">{_f(n, "%.4f")}</float_array><technique_common>'
                f'<accessor source="#g{i}na" count="{len(n)}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>')
        inputs = (f'<input semantic="VERTEX" source="#g{i}v" offset="0"/><input semantic="NORMAL" source="#g{i}n" offset="1"/>')
        nidx = 2
        if p['tex'] is not None:
            uv = np.asarray(p['uv'], float)   # trimesh UV'yi zaten COLLADA yonunde (v=0 alt) verir
            srcs += (f'<source id="g{i}t"><float_array id="g{i}ta" count="{uv.size}">{_f(uv, "%.5f")}</float_array><technique_common>'
                     f'<accessor source="#g{i}ta" count="{len(uv)}" stride="2"><param name="S" type="float"/><param name="T" type="float"/></accessor></technique_common></source>')
            inputs += f'<input semantic="TEXCOORD" source="#g{i}t" offset="2" set="0"/>'
            nidx = 3
        idx = np.empty((len(f), 3, nidx), int)
        idx[:, :, 0] = f; idx[:, :, 1] = np.arange(len(f))[:, None]
        if nidx == 3: idx[:, :, 2] = f
        geos.append(f'<geometry id="g{i}"><mesh>{srcs}<vertices id="g{i}v"><input semantic="POSITION" source="#g{i}p"/></vertices>'
                    f'<triangles count="{len(f)}" material="mat{i}">{inputs}<p>{" ".join(map(str, idx.ravel()))}</p></triangles></mesh></geometry>')
        bind = '<bind_vertex_input semantic="UVSET0" input_semantic="TEXCOORD" input_set="0"/>' if p['tex'] is not None else ''
        nodes.append(f'<node id="n{i}" name="n{i}"><instance_geometry url="#g{i}"><bind_material><technique_common>'
                     f'<instance_material symbol="mat{i}" target="#m{i}">{bind}</instance_material></technique_common></bind_material></instance_geometry></node>')
    doc = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">'
           '<asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>'
           + (f'<library_images>{"".join(imgs)}</library_images>' if imgs else '') +
           f'<library_effects>{"".join(eff)}</library_effects>'
           f'<library_materials>{"".join(mats)}</library_materials>'
           f'<library_geometries>{"".join(geos)}</library_geometries>'
           f'<library_visual_scenes><visual_scene id="Scene" name="Scene">{"".join(nodes)}</visual_scene></library_visual_scenes>'
           '<scene><instance_visual_scene url="#Scene"/></scene></COLLADA>\n')
    open(fname, 'w').write(doc)

def main(src, outdir):
    parts = load(src)
    G = collections.defaultdict(list)
    for p in parts: G[group(p['path'])].append(p)

    links = {'base': (G['base'], np.zeros(3)),
             'pan':  (G['pan'], PAN_ORIGIN),
             'tilt': (G['tilt'], TILT_ORIGIN)}
    info = {}
    for name, (items, origin) in links.items():
        ms = build_meshes(items, origin/1000)
        export_dae(ms, f"{outdir}/{name}.dae", name)
        b = trimesh.util.concatenate([x['mesh'] for x in ms]).bounds
        info[name] = dict(origin_m=(origin/1000).round(5).tolist(),
                          bbox_min_m=b[0].round(5).tolist(), bbox_max_m=b[1].round(5).tolist(),
                          faces=int(sum(len(x['mesh'].faces) for x in ms)), parts=len(ms))
    info['camera_in_tilt_m'] = ((CAMERA_LENS - TILT_ORIGIN)/1000).round(5).tolist()
    info['muzzle_in_tilt_m'] = ((MUZZLE - TILT_ORIGIN)/1000).round(5).tolist()
    info['dropped_parts'] = len(G['drop'])
    print(json.dumps(info, indent=2))
    json.dump(info, open(f"{outdir}/frames.json", 'w'), indent=2)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.')
