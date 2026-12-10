#!/usr/bin/env python3
"""Clip the inferior arterial walls and cap the exact new boundary at one axial level."""
import collections
import json
import pathlib
import runpy
import sys

import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy


def trim(folder, row, z):
    stem = folder / row['bin']
    p0 = np.fromfile(str(stem) + '.pos', '<f4').reshape(-1, 3)
    n0 = np.fromfile(str(stem) + '.nrm', '<f4').reshape(-1, 3)
    f0 = np.fromfile(str(stem) + '.idx', '<u4').reshape(-1, 3)
    assert np.isfinite(p0).all() and np.isfinite(n0).all()
    assert not np.any(p0[:, 2] == z), 'Use a plane between sampled vertices'
    assert p0[:, 2].min() < z < p0[:, 2].max()
    mask = (p0[:, 2] > z)[f0]
    original = f0[mask.all(axis=1)]
    crossed = np.flatnonzero(mask.any(axis=1) & ~mask.all(axis=1))
    pnew, nnew, fnew, intersections = [], [], [], {}

    def crossing(i, j):
        edge = tuple(sorted((int(i), int(j))))
        if edge not in intersections:
            a, b = edge
            pa, pb = p0[[a, b]].astype('f8')
            w = (z-pa[2])/(pb[2]-pa[2])
            x = pa+w*(pb-pa); x[2] = z
            na, nb = n0[[a, b]].astype('f8')
            n = na+w*(nb-na)
            intersections[edge] = len(p0)+len(pnew)
            pnew.append(x)
            nnew.append(n / np.linalg.norm(n))
        return intersections[edge]

    for i in crossed:
        f = f0[i]; flags = mask[i]
        loop = []
        for j in range(3):
            k = (j+1)%3
            if flags[j]: loop.append(int(f[j]))
            if flags[j] != flags[k]: loop.append(crossing(f[j], f[k]))
        for j in range(1, len(loop)-1):
            fnew.append((loop[0], loop[j], loop[j+1]))

    # Connect the exact new open wall edges. All original vertices above the
    # plane, including the proximal ICA/ECA seams, remain bit-identical.
    p = np.vstack((p0, np.array(pnew, '<f4')))
    n = np.vstack((n0, np.array(nnew, '<f4')))
    wall = np.vstack((original, np.array(fnew, '<u4')))
    points, remap = np.unique(p[len(p0):], axis=0, return_inverse=True)
    edges = collections.Counter()
    for a,b,c in fnew:
        for i,j in ((a,b),(b,c),(c,a)):
            if i >= len(p0) and j >= len(p0):
                k,l = int(remap[i-len(p0)]),int(remap[j-len(p0)])
                if k != l: edges[tuple(sorted((k,l)))] += 1
    border = {edge for edge, count in edges.items() if count == 1}
    graph = collections.defaultdict(list)
    for u,v in sorted(border):
        graph[u].append(v)
        graph[v].append(u)
    assert len(graph) >= 3 and all(len(v)==2 for v in graph.values()), 'Cut must produce a simple closed ring'
    first = min(graph)
    current, previous = first, None
    ring = []
    while not ring or current != first:
        assert current not in ring, 'Invalid cut contour'
        ring.append(current)
        following = next(vertex for vertex in graph[current] if vertex != previous)
        previous, current = current, following
    assert len(ring) == len(graph), 'Unexpected additional cut contours'
    cp = points[ring]
    line = vtk.vtkCellArray()
    line.InsertNextCell(len(cp)+1)
    vp = vtk.vtkPoints()
    for i,point in enumerate(cp):
        vp.InsertNextPoint(*map(float, point))
        line.InsertCellPoint(i)
    line.InsertCellPoint(0)
    contour = vtk.vtkPolyData(); contour.SetPoints(vp); contour.SetLines(line)
    fill = vtk.vtkContourTriangulator(); fill.SetInputData(contour); fill.Update()
    mesh = fill.GetOutput()
    assert mesh.GetNumberOfPolys()==len(ring)-2, 'Cap triangulation was incomplete'
    caps = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    assert np.array_equal(vtk_to_numpy(mesh.GetPoints().GetData()), cp), 'Cap points must exactly match the wall'
    tri = cp[caps].astype('f8')
    cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
    assert np.all(cross != 0), 'Cap must have only positive-area triangles'
    caps[cross>0] = caps[cross>0][:,[0,2,1]]
    assert np.all(cp[:,2]==z)
    used, remapped = np.unique(wall, return_inverse=True)
    outp = np.vstack((p[used], cp))
    outn = np.vstack((n[used], np.tile(np.array([0,0,-1],'<f4'), (len(cp),1))))
    outf = np.vstack((remapped.reshape(-1,3),caps+len(used))).astype('<u4')
    assert np.all(outp[:,2]>=z)
    outp.tofile(str(stem)+'.pos'); outn.tofile(str(stem)+'.nrm'); outf.tofile(str(stem)+'.idx')
    return dict(row, min=outp.min(axis=0).tolist(), max=outp.max(axis=0).tolist(), triangles=len(outf),
                capTriangles=len(caps),capAreaMm2=round(float(np.abs(cross).sum()/2),6),
                removedHeightMm=round(z-float(p0[:,2].min()),6),originalTriangles=len(f0))


def residuals(folder):
    # Repack the byte-identical compressed buffers for every other active node.
    # The original starter file can then be omitted from the website.
    packer=runpy.run_path(str(pathlib.Path(__file__).with_name('build-loading-packs.py')))
    for k,record in enumerate(json.loads((folder/'residual.json').read_text())):
        src = pathlib.Path(record['source'])
        doc, blob = packer['read_glb'](src)
        names = set(record['nodes'])
        (folder/f'residual-{k}.glb').write_bytes(packer['extract'](doc,blob,names))


if __name__ == '__main__':
    directory = pathlib.Path(sys.argv[1])
    plane_z = float(sys.argv[2])
    rows = json.loads((directory/'rows.json').read_text())
    result=[trim(directory,row,plane_z) for row in rows]
    residuals(directory)
    (directory/'trimmed.json').write_text(json.dumps(result))
