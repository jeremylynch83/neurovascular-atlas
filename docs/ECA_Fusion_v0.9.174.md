# ECA fusion v0.9.174

Both ECA trees now have a joined exterior wall rather than overlapping, individually capped branches. Each tree contains all 113 named source parts. The trees remain separate volumes, sealed at their original common-carotid interfaces. This release does not join the ECAs to the CCA/ICA circulation. Potential anastomotic channels remain separate and retain their classification, geometry and connection records.

Small internal gaps were bridged locally. Three detached branch roots required links of 1.83-1.89 mm. Four unintended remote contacts were separated by smooth local offsets of at most 0.08 mm; branch endpoints and potential-channel ports were pinned. No global smoothing or vessel decimation was applied to the saved meshes. Shared border normals are identical and encoded as normalised signed 16-bit vectors; positions retain full float32 precision.

The right exterior has 1,883,514 triangles and the left 1,945,774. Each saved tree has zero boundary edges, non-manifold edges, disconnected vertex fans or collapsed indexed triangles after exact coordinate welding. STL round trips also pass watertightness, consistent winding and positive volume checks. Individual named exterior patches intentionally share borders and are not independently closed; their separate contrast isolation surfaces are closed.

All 605 contrast courses retain their previous selectable status and full safe ranges. Unchanged arterial positions, indices, normals and formats are byte-identical. Brain, skull, veins and potential anastomosis containers are byte-identical.

## Authoring sequence

The revision tools are probe-eca174.py, fuse-eca174.py, separate-eca174.py, clean-eca174.py and write-eca174.py, in that order. They use the pre-fusion release as input. Numerical NPZ caches and generated STLs are excluded from the application archive. The current editable geometry is retained through the lossless source-storage restore process.

The review image is a software render of the full saved ECA surface, using a z-buffer and interpolated normals. Optional STL exports use the full saved geometry in millimetres.
