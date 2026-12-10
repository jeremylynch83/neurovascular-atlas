# Simulator posterior circulation in the Atlas

The Atlas **Sim** view uses the current InterventionSim **Normal / eca010**
posterior surface. The rest of the imported arterial model still comes from
the original 0.073 import. The reference Atlas, DSA data, names, hierarchy,
presets, and non-arterial anatomy are unchanged.

The donor surface is registered in Atlas millimetres with the existing Sim
transform. The normal-case territory graph restricts the transfer to the two
vertebral routes and their posterior descendants. Vertebral V1–V4 and PICA
P1–P5 share vertices between consecutive labels. The vertebral transition
stations follow the atlas boundary intent on the revised route. Bilateral
PICA transitions use the original endpoints and along-vessel distances.
Basilar, SCA, AICA, PCA and their confidently matched named branches retain
their Atlas IDs. The separate simulator-render-only unnamed branch asset is
not imported. Unmatched donor routes are recorded in the Sim index.

The Sim index records the donor commit, input SHA-256 hashes, applied gates,
the matched Atlas IDs and the number of superseded faces removed from the
previous unresolved mesh. The cut at the inferior end of the vertebral
arteries is unchanged.

## Regenerate from the 0.9.181 baseline

From the donor commit recorded in the Sim index, unpack the simulator and
use its `anatomy-atlas177/posterior-arm180/export_mesh.py eca010` tool to
export positions, indices, the territory map and its route graph. Run
the following from an Atlas checkout with the original Sim index and packs.
Python authoring requires NumPy and SciPy. The website does not require Python
to render the generated packs.

```sh
node tools/posterior-sim-glb.mjs decode /path/to/export
python3 tools/transfer-posterior-sim.py /path/to/export
node tools/posterior-sim-glb.mjs pack /path/to/export
node tools/validate-posterior-sim.mjs
```

Validation decodes the GLB payloads and checks their hashes, picks each of the
27 primary meshes with the viewer's 3D library, checks the shared boundaries
between successive PICA and vertebral segments, and verifies unilateral and
bilateral vertebrobasilar presets. The viewer's existing catalogue and loading
regressions apply to the unchanged reference model.
