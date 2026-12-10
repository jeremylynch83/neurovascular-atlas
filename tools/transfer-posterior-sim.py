#!/usr/bin/env python3
"""Transfer the simulator Normal case's posterior arterial surface to Atlas IDs.

Input directory: exported eca010 positions.bin, indices.bin, territory-map.bin,
territory.json, plus the old index's unresolved.pos/.idx (posterior-sim-glb
decode). Run from the Atlas root, then run posterior-sim-glb.mjs pack.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

BASE = Path('public/anatomy')
VA = 'artery.posterior.vertebral_'
POST = 'artery.posterior.'
PICA = POST + 'pica_'
UNRESOLVED = 'sim.vessel.unresolved'


def load(path):
    return json.loads(path.read_text())


def slices(array):
    return np.split(array, np.flatnonzero(np.diff(array) != 1) + 1)


def submesh(verts, faces):
    used, remap = np.unique(faces, return_inverse=True)
    return verts[used], remap.reshape(-1, 3).astype('<u4'), used


def components(faces, labels):
    edges = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]], axis=2).reshape(-1, 2)
    keys = (edges[:, 0].astype('u8') << 32) | edges[:, 1]
    order = np.argsort(keys)
    near = keys[order][1:] == keys[order][:-1]
    a, b = order[:-1][near] // 3, order[1:][near] // 3
    matches = labels[a] == labels[b]
    graph = coo_matrix((np.ones(matches.sum(), 'u1'), (a[matches], b[matches])),
                       shape=(len(faces), len(faces))).tocsr()
    return connected_components(graph, directed=False)[1], a, b


def transfer(work):
    idx = load(BASE / 'simulator-anatomy/index.json')
    atlas = {r['id']: r for r in load(BASE / 'manifest.json')['structures']}
    flow = load(Path('anatomy/reference-data/dsa-flow.json'))['entries']
    graph = load(work / 'territory.json')
    gp = np.array(graph['points'])
    parent = np.array(graph['parent'])
    shift = np.array(idx['registrationAtlasToSimulatorMm'])
    verts = np.fromfile(work/'positions.bin', '<f4').reshape(-1, 3)
    faces = np.fromfile(work/'indices.bin', '<u4').reshape(-1, 3)
    territory = np.fromfile(work/'territory-map.bin', '<u2')
    if len(verts) != len(territory) or faces.max() >= len(verts) or territory.max() >= len(gp):
        raise ValueError('Donor mesh and route map do not agree')
    assert (parent[[4913, 6406, 5591, 6514, 5420, 6245, 5517, 6335]] ==
            [291, 269, 5004, 6498, 5040, 5040, 5026, 5026]).all(), 'Unexpected Normal-case route graph'

    ids = list(atlas)
    idnum = {v:i for i,v in enumerate(ids)}
    node_labels = np.full(len(gp), -1, dtype='i4')

    def setrange(first, last, id):
        if id not in atlas or not atlas[id].get('asset'):
            raise ValueError('No Atlas geometry binding for ' + id)
        node_labels[first:last+1] = idnum[id]

    gates = {}
    # Project the Atlas cut stations onto each corresponding route, not onto other
    # neighbouring vessels. The V3 entry is on the upper cervical (C2) ascent;
    # the V4 entry is on the medial, cranially directed limb of the loop.
    va_cuts = {'right': (4913, 4932, 4979, 5000, 5024),
               'left': (6406, 6424, 6469, 6489, 6514)}
    for side, nodes in va_cuts.items():
        for i,(first,end) in enumerate(zip(nodes,nodes[1:]),1):
            setrange(first,end-1,VA+side+f'.segment.v{i}')
        gates[VA+side] = list(nodes)
    setrange(5024,5042,POST+'basilar')
    for side, start, p2, end, sca, aica, pica in (
        ('right',5044,5051,5085,(5420,5452),(5517,5554),(5591,5642)),
        ('left',5875,5881,5915,(6245,6278),(6335,6370),(6514,6567)),
    ):
        setrange(start,p2-1,POST+f'pca_p1_{side}')
        setrange(p2,end,POST+f'pca_p2_p3_{side}')
        setrange(*sca,POST+'sca_'+side)
        setrange(*aica,POST+'aica_'+side)
        first,last = pica
        route = gp[first:last+1]
        arc = np.r_[0,np.linalg.norm(np.diff(route,axis=0),axis=1).cumsum()]
        keys = [PICA+side+f'.segment.p{i}' for i in range(1,6)]
        ref = [np.array(flow[key]['points'])+shift for key in keys]
        ref_l = np.array([np.linalg.norm(np.diff(q,axis=0),axis=1).sum() for q in ref])
        targets = np.cumsum(ref_l) / ref_l.sum() * arc[-1]
        cuts = [first]
        for points,target in zip(ref[:-1],targets):
            cost = np.linalg.norm(route-points[-1],axis=1) + 0.30*np.abs(arc-target)
            cost[np.abs(arc-target) > 7] = np.inf
            cost[:cuts[-1]-first+2] = np.inf
            cuts.append(first+int(cost.argmin()))
        cuts.append(last+1)
        for start,end,key in zip(cuts,cuts[1:],keys):
            setrange(start,end-1,key)
        gates[PICA+side] = cuts

    # One consecutive run is one donor branch. Use the whole path to match
    # remaining real branches. Never accept a match from a point near a crossing.
    posterior = np.zeros(len(gp), bool)
    posterior[[4913,6406]] = True
    while True:
        more = posterior | ((parent >= 0) & posterior[parent.clip(min=0)])
        if np.array_equal(more,posterior):
            break
        posterior = more
    # Named branch continuations can share consecutive parent indices with a
    # main stem. Start a separate run when crossing a named stem's gate.
    for start,end,key in (
        (5043,5043,POST+'pca_p1_left'),
        (5086,5108,POST+'pca_calcarine_right'),
        (5453,5467,POST+'sca_vermian_right'),
        (6279,6293,POST+'sca_vermian_left'),
        (5643,5657,POST+'pica_vermian_right'),
        (6568,6582,POST+'pica_vermian_left'),
        (6629,6635,POST+'pica_medullary_perforator_left'),
    ):
        setrange(start,end,key)
    free = node_labels < 0
    branch_starts = np.r_[0,np.flatnonzero(
        (parent[1:] != np.arange(len(gp)-1)) | (free[1:] != free[:-1]))+1,len(gp)]

    ref = [(i,np.array(f['points'])+shift) for i,f in flow.items()
           if f.get('points') and i in atlas and atlas[i].get('asset')]
    ref_pos = np.concatenate([p for _,p in ref])
    ref_num = np.repeat([idnum[i] for i,_ in ref],[len(p) for _,p in ref])
    ref_tree = cKDTree(ref_pos)
    taken = set(node_labels[node_labels>=0])
    branch_matches = []
    skipped = []
    for start,end in zip(branch_starts,branch_starts[1:]):
        if not posterior[start] or np.any(node_labels[start:end]>=0):
            continue
        probe = gp[start + (end-start>=4):end]
        d, match = ref_tree.query(probe)
        group = Counter(ref_num[match].tolist())
        target, votes = group.most_common(1)[0]
        id = ids[target]
        if ((id.startswith(POST) or id.startswith('artery.amendment.') or
             id.startswith('artery.anterior.posterior_communicating')) and
            target not in taken and votes/len(probe) >= .65 and np.median(d) <= 2.0):
            setrange(start,end-1,id)
            taken.add(target)
            branch_matches.append((int(start),int(end-1),id))
        else:
            skipped.append((int(start),int(end-1),id,round(float(np.median(d)),2)))

    # The territory file is per vertex. Use the plurality route on each face.
    # On split votes, use the territory of the triangle corner closest to the
    # triangle's centroid instead of ordering by label number.
    keep = (posterior[territory[faces]].sum(axis=1) >= 2)
    faces = faces[keep]
    votes = node_labels[territory[faces]]
    labels = votes[:,0].copy()
    labels[votes[:,1] == votes[:,2]] = votes[votes[:,1]==votes[:,2],1]
    three = (votes[:,0]!=votes[:,1]) & (votes[:,0]!=votes[:,2]) & (votes[:,1]!=votes[:,2])
    xyz = verts[faces[three]]
    sel = np.argmin(((xyz-xyz.mean(axis=1,keepdims=True))**2).sum(2),axis=1)
    labels[three] = votes[three,sel]
    # Match the original atlas cut rather than exporting access anatomy.
    floor = idx['vertebralInletCutSimulatorZMm']
    valid = (labels >= 0) & np.any(verts[faces,2] >= floor,axis=1)
    verts, faces, labels = clip_floor(verts, faces[valid], labels[valid], floor)
    verts = (verts.astype('f8')-shift).astype('<f4')

    # Repair small disconnected label islands using adjacent mapped faces,
    # keeping the donor geometry and shared vertices intact.
    comp,a,b = components(faces,labels)
    weights = np.bincount(comp)
    neighbours = defaultdict(Counter)
    cross = comp[a] != comp[b]
    for ai,bi in zip(a[cross],b[cross]):
        neighbours[comp[ai]][labels[bi]] += 1
        neighbours[comp[bi]][labels[ai]] += 1
    changes = {k: counts.most_common(1)[0][0] for k,counts in neighbours.items()
               if weights[k] <= 25}
    if changes:
        reassigned = np.full(len(weights),-1,'i4')
        for k,v in changes.items():reassigned[k]=v
        update = reassigned[comp] >= 0
        labels[update] = reassigned[comp[update]]

    # Normals computed on the whole imported surface, then copied to each
    # label. They therefore agree along every shared label boundary.
    nn = normals(verts,faces)
    meshes = []
    main = {id for id in atlas if id == POST+'basilar' or
            (id.startswith((VA,PICA)) and '.segment.' in id)} | {
              POST+stem+'_'+side for side in ('left','right') for stem in ('pca_p1','pca_p2_p3','sca','aica')}
    final_components, _, _ = components(faces,labels)
    quality = {}
    for label in np.unique(labels):
        id = ids[label]
        sel = labels == label
        row = atlas[id]
        if id in main:
            counts = np.unique(final_components[sel],return_counts=True)[1]
            largest = counts.max()/counts.sum()
            quality[id] = {'triangles':int(sel.sum()),'largestConnectedFaceFraction':round(float(largest),4)}
        stage = 0 if id.startswith(VA) or id==POST+'basilar' or '.pca_p1_' in id else (1 if id in main else 2)
        add_mesh(work,meshes,id,row['name'],row['asset']['node'],stage,verts,faces[sel],nn)
    if not main <= set(quality) or any(q['triangles'] < 100 for q in quality.values()):
        raise ValueError('A main posterior artery did not receive usable geometry')

    # Remove the corresponding mislabelled surface from the old unresolved
    # pack. Keep unresolved non-posterior areas as before. Compare to both
    # reference routes and the new transferred wall to handle displaced loops.
    oldp = np.fromfile(work/'unresolved.pos','<f4').reshape(-1,3)
    oldf = np.fromfile(work/'unresolved.idx','<u4').reshape(-1,3)
    oldc = oldp[oldf].mean(axis=1)
    mirrored = {r['id'] for r in meshes}
    _, nearest = ref_tree.query(oldc + shift,workers=-1)
    ref_scope = np.isin(ref_num[nearest],[idnum[id] for id in mirrored])
    new_tree = cKDTree(verts[np.unique(faces)])
    dnew,_ = new_tree.query(oldc,workers=-1)
    oldd,_ = ref_tree.query(oldc + shift,workers=-1)
    superseded = ref_scope | ((dnew < 1.2) & (dnew+.30 < oldd))
    unresolved = oldf[~superseded]
    add_mesh(work,meshes,UNRESOLVED,'Unresolved vessel surface','Unresolved vessel surface',4,
             oldp,unresolved,normals(oldp,oldf))

    (work/'meshes.json').write_text(json.dumps(meshes))
    audit = {
       'case':'InterventionSim Normal (eca010)', 'donorCommit':'9aa8be06b2ba9737a6d9858e2246e75060c941a5',
       'donorSha256':{name:hashlib.file_digest((work/name).open('rb'),'sha256').hexdigest()
                      for name in ('positions.bin','indices.bin','territory-map.bin','territory.json')},
       'sourceAtlas':idx['release'],'includedAtlasIds':sorted(mirrored),
       'removedUnresolvedPosteriorTriangles':int(superseded.sum()),
       'routeBoundaries':gates,'matchedBranches':branch_matches,
       'unmatchedDonorRoutes':skipped,'mainVesselCoverage':quality,
    }
    (work/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('Mapped Atlas IDs:',len(mirrored),'main IDs:',len(quality),
          'removed old unresolved posterior triangles:',int(superseded.sum()))
    for id,q in quality.items(): print(id,*q.values())


def clip_floor(v, f, label, z):
    above = v[f,2] >= z
    full = above.all(axis=1)
    cut_faces, cut_labels, new, edges = [], [], [], {}
    for row,flags,value in zip(f[~full],above[~full],label[~full]):
        poly = []
        for i in range(3):
            j = (i+1)%3
            if flags[i]: poly.append(int(row[i]))
            if flags[i] != flags[j]:
                a,b = sorted((int(row[i]),int(row[j])))
                if (a,b) not in edges:
                    q,r = v[[a,b]].astype('f8')
                    p = q+(r-q)*((z-q[2])/(r[2]-q[2]))
                    edges[a,b] = len(v)+len(new)
                    new.append(p)
                poly.append(edges[a,b])
        for j in range(1,len(poly)-1):
            cut_faces.append([poly[0],poly[j],poly[j+1]])
            cut_labels.append(value)
    if not new:
        return v, f, label
    return (np.vstack((v,np.array(new,'<f4'))),
            np.vstack((f[full],np.array(cut_faces,'<u4'))),
            np.r_[label[full],np.array(cut_labels,'i4')])


def normals(v,f):
    a,b,c = v[f].transpose(1,0,2)
    surface = np.cross(b-a,c-a)
    acc = np.zeros_like(v)
    for i in range(3): np.add.at(acc,f[:,i],surface)
    length = np.linalg.norm(acc,axis=1)
    np.divide(acc,length[:,None],where=length[:,None]>0,out=acc)
    return acc


def add_mesh(work,meshes,id,name,node,stage,v,f,n):
    p,f,used = submesh(v,f)
    if not len(f): raise ValueError('Empty asset: '+id)
    bin = 'output-'+str(len(meshes))
    p.astype('<f4').tofile(work/(bin+'.pos'))
    n[used].astype('<f4').tofile(work/(bin+'.nrm'))
    f.tofile(work/(bin+'.idx'))
    meshes.append(dict(id=id,name=name,node=node,stage=stage,bin=bin,triangles=len(f),
                       min=p.min(0).tolist(),max=p.max(0).tolist()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    transfer(parser.parse_args().work)
