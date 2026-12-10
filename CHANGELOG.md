## 0.9.181

- Import the normal arterial display surface from InterventionSim 0.073 into the atlas 3D view. This includes the simulated MMA calibre and taper, widened V1 walls and the fused branch junctions.
- Trim the lower carotid and subclavian access. Use the existing atlas IDs and names for 764 mapped arterial parts, with an explicit unresolved entry for remaining faces.
- Keep the reference geometry and its DSA tools accessible through the DSA button. The Sim button returns to the imported geometry.

## 0.9.180

- Fit bilateral ECA, STA and MMA junctions, the basilar apex and both proximal PCAs to the InterventionSim repairs.
- Apply the bilateral distal MMA taper at the foramen spinosum and adapt both V1 courses within the atlas vertebral segments.
- Replace eight right A1 faces at the A1-A2/ACom junction using their matching simulator patch boundaries.
- Retain the names and stable IDs for all edited atlas segments, rebuild the affected DSA data and preserve the existing branch graph.
- See `docs/revision180-simulator-mesh-backport.json` for individual mesh edits and scope.

## 0.9.179

- Fit the atlas surfaces at both ECA and STA origins, the basilar apex and the right proximal PCA to the local InterventionSim repairs.
- Preserve structure IDs, plain-text names, branch relationships, triangle indices and shared atlas boundaries.
- Rebuild the affected loading packs and DSA projection data. The existing contrast courses remain enclosed.
- Record accepted local fits and deferred junction work in `docs/revision179-simulator-mesh-backport.json`.

## 0.9.178

- Transfer the simulator’s closed mesh repairs for the left posterior inferolateral trunk branch and three left arterial anastomoses.
- Update the inferolateral trunk’s contrast surface and course. Preserve the other decoded mesh payloads.

## 0.9.177

- Include arterial anastomoses in the arterial mesh size.
- Store anastomosis geometry once in the release ZIP. The authoring GLB is restored byte for byte from the loading pack and a small source fragment.

## 0.9.176

- Reduce vessel, brain and skull mesh density using independently checked decimation candidates.
- Preserve shared vessel borders, joined cerebral and ECA manifold walls, separate closed contrast surfaces and exact brain landmark positions.
- Retain original geometry wherever simplification fails a quality or topology check.
- Record measured savings, error limits and comparison renders in docs/revision176-*.json.

## 0.9.175

- Smooth the short ascending petrous-to-cavernous ICA kink on both sides with a local cross-section bridge.
- Preserve vessel calibre, the surrounding curves, all branch topology and triangle counts.
- Update matching closed DSA isolation surfaces and course bindings.
- Verify the decoded arterial wall remains watertight and preserve every other arterial mesh payload exactly.

## 0.9.174

- Fuse each ECA tree into a closed exterior wall, retaining all 113 named parts per side.
- Join detached branch roots and small disconnected source fragments locally.
- Separate four unintended contacts with course adjustments of at most 0.08 mm, preserving potential anastomotic attachment points.
- Remove internal caps and verify zero boundary edges, non-manifold edges, pinched vertex fans and collapsed triangles in each saved ECA tree.
- Retain individual branch selection and closed contrast isolation surfaces, distal taper and catalogue connections.
- Preserve all other arterial mesh payloads and the brain, skull, venous and potential anastomosis geometry exactly.

## 0.9.173

- Repair non-manifold arterial edges and pinched vertex fans in 15 visible parts.
- Repair the affected contrast surfaces and seven further closed isolation meshes.
- Retain triangle counts, vessel courses, fine tips and catalogue connections.
- Preserve the existing joined ICA/ACA/MCA/posterior wall.

## 0.9.172

- Remove unused accessors and obsolete binary buffers from brain, skull, venous and anastomosis GLBs.
- Verify exact live positions, indices, normals and accessor formats for every modified container.
- Update container checksum bindings without altering anatomy, brain anchors or contrast data.

## 0.9.171

- Reduce arterial mesh density with fixed branch borders and surface-distance checks.
- Compact the source GLB to remove obsolete mesh buffers.
- Omit historical numerical authoring caches from this release. Current editable anatomy is retained in the losslessly restored GLB.

## 0.9.170

- Reduce 39 posterior-circulation perforators and retain a smooth distal taper.
- Smooth native posterior vessel walls while retaining the existing courses.
- Repair native junction gaps and fuse posterior/PCOM anatomy with the accepted anterior cerebral arterial exterior.
- Retain named branches and closed contrast-isolation surfaces.

## 0.9.160

- Reconstruct bilateral proximal maxillary artery walls with a tubular profile.
- Fit the larger wall to native side-branch rings and retain the native small branches.
- Correct the adjoining distal ECA/ST junction and reconcile shared interfaces.
- Preserve the distal IMA, ICA/ophthalmic, V4/PICA and other reviewed geometry.
- Retain lossless loading packs and the GitHub publishing repair from v0.9.159.

## 0.9.159

Reuse lossless arterial packs and small fragments for GitHub storage. Restore the
complete authoring model byte for byte during builds and development. Preserve
authoring edits and refresh source storage during normal builds. Check staged
blob sizes and repair rejected unpublished model commits while retaining a backup
branch and published history. Report push errors without assuming an OAuth issue.
Geometry, progressive loading order and viewer behaviour remain unchanged.
