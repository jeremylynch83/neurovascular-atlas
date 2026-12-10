## Neurovascular Atlas viewer

The viewer opens with the simulator-derived arterial surface, registered in Atlas RAS millimetres. This includes the updated posterior circulation and the existing vessel names, segments and anatomical presets. The skull, brain and venous models are unchanged.

Both common carotids terminate at the same horizontal plane, Atlas RAS z = −55 mm. This keeps about 17 mm of common carotid beneath each bifurcation. Both vertebral arteries end in V2 on the same plane, with no V1 surface shown. The V1 labels remain searchable. All four inferior ends have flat caps. From each pre-trim mesh baseline, use `node tools/trim-simulator-carotids.mjs` for the carotids and add `--vertebrals` to align the vertebral ends. Offline authoring uses Python, NumPy and VTK.

The angiography viewer and alternate reference geometry view have been retired. The website does not publish the DSA flow or isolation meshes, nor the duplicate reference arterial packs. The original authoring geometry and the former DSA flow/surface data remain available for offline anatomical work in the repository.

## v0.9.169: smooth ICA-T wall blending

Both ICA termini have broad geometric fillets into A1 and M1. A local 9 mm fairing region rounds the abrupt Boolean collars and the old ICA stump corners, with a gentle A1 calibre compensation. Dense folded seam facets are repaired after fairing. The distal vessel courses, taper and small branch surfaces are retained. The complete exterior remains one connected watertight surface; named parts retain shared boundaries and normals.

DSA isolation proxies follow the local deformation and subdivision and remain separately closed for injections. Closure, centreline enclosure and inlet-clearance checks are repeated on the exact decoded app geometry and the standalone STL. Normal builds use saved geometry. Offline authoring uses tools/smooth-ica-termini169.py followed by tools/write-smoothed169.py with v0.9.168 alongside this folder and numpy/scipy/trimesh/vtk/pymeshfix installed.

## v0.9.168: joined watertight ICA / ACA / MCA exterior

The 132 named ICA, ACA/ACom and MCA parts form one connected closed exterior. Both ICA-T junctions have internal inlet clearance, and internal overlapping branch caps are removed by Boolean union. Native ICA walls are repaired as continuous surfaces before fusion. The v0.9.167 curves and taper are retained, with four small local branch separations and short A1/M1 inlet extensions. Catalogue identities, parent relationships and selection remain in place.

Individual named display parts are exterior patches sharing exactly matching borders and normals. They must be combined to recover the complete watertight surface. DSA retains separately closed per-part isolation proxies for selective injections. Potential anastomotic channels retain their separate classification and original geometry; other vascular territories are outside this fusion.

The complete fused surface is also available in anatomy/generated/anterior-circulation-watertight.stl. Decoded-app and STL closure, winding, positive volume, one-component continuity, centreline enclosure and ICA-T clearance are checked in docs/revision168-watertight.json. Source geometry and source-storage checks accompany this release.

Normal builds use the saved geometry and do not run Boolean fusion. Offline fusion uses tools/fuse-anterior-circulation.py with v0.9.167 alongside this folder and Python numpy, scipy, vtk, manifold3d, trimesh and networkx. Further course editing should use the pre-fusion v0.9.167 tube source and rerun fusion; named fused patches do not retain the original ring indexing. No deployment was performed.

## v0.9.167: ACA regional placement correction

The reviewed v0.9.166 curves are transported using broad, smooth displacements. The A2-A3 sweep moves posteriorly towards the callosal genu, and the middle/distal pericallosal course lifts above the callosal body. Daughter origins and potential-channel attachments follow their parents. All radius profiles, including AR09 enlargement and fine terminal taper, are retained. The small perforators, existing graph and external endpoints persist. MCA and ICA geometry are unchanged. Exact brain-triangle avoidance is not attempted.

The anatomical review shows the actual saved meshes in sagittal projection, with the corpus callosum and right cingulate structures displayed behind the vessels for clarity. The dashed line is the previous pericallosal course. The authoring script is tools/reposition-aca.py and requires v0.9.166 alongside this folder. ICA-T junctions remain overlapping surfaces, not fused lumens.

## v0.9.166: broad ACA sweeps and anterior AR09

Both ACA trees now use broad, continuous spline sweeps in a shared anatomical frame. This avoids compressing every planned branch independently into its previous endpoint direction. The pericallosal backbone is continuous across A2-A5; callosomarginal and cortical branches use longer arcs. AR09 (right anterior internal frontal) leaves the retained callosomarginal parent earlier, initially travels anteriorly with little lateral displacement, and has 1.30 times its previous radius profile. The corresponding left branch also has a forward course. Other branch radii, small perforators and distal taper are retained. All 48 ACA/ACom parts, eight related potential channels and catalogue relationships persist; the accepted MCA meshes are unchanged.

The oblique plan guides contour motifs rather than calibrated patient geometry. Brain intersections are accepted. Individual branch walls overlap at junctions; this release is not a fused lumen for physics export. See docs/revision166-* for checks and the saved mesh review. Ordinary builds use the saved source. The offline authoring command is `python3 tools/apply-aca-sweeps.py`; it requires v0.9.165 beside this folder and always rebuilds from that fixed baseline.

## v0.9.165: ACA and ACom course refinement

Both ACA trees use the new angiographic contour motifs, fitted to retained model depth, branch territories and the conservative inner-skull envelope. A1 and proximal A2 bows are more pronounced. The ACom remains short; full per-ring vessel-radius profiles preserve fine perforators and distal taper. All 48 ACA/ACom parts, eight related potential channels and their endpoint relationships are retained. The accepted MCA refinements remain in place.

The oblique angiogram is used for contour guidance, not a calibrated recovery of patient 3D geometry. Brain mesh intersections are accepted in the approximate regional fit. Junctions use overlapping individually closed vessel surfaces; this is an anatomy-viewer/DSA model, not a fused lumen for simulator physics export.

Use the included inr-anatomy.sh with this standard-named ZIP. Check docs/revision165-* for geometry, joins, DSA and build verification. Offline authoring scripts require the stated earlier baseline beside this folder; ordinary builds restore and package the already edited source automatically.

## v0.9.161: MCA morphology

Both MCA trees are rebuilt as smooth, tapered illustrative tubes along the reviewed courses. All 70 MCA parts and eight MCA-related potential connection channels are retained. Small lenticulostriate diameters are reduced. ACA meshes are retained for a subsequent revision. Brain intersections are accepted in this approximate fit; the final vessel walls pass the conservative inner-skull envelope check.

Named parts meet through overlapping closed exteriors. This is a display and DSA reconstruction, not a Boolean-unioned lumen suitable for physics export without further processing. Potential links retain their existing classification. Physical joins, unchanged geometry, mesh containment and all 70 changed DSA courses are checked in docs/revision161-*. The production build passes.

Run the included installer as for earlier atlas releases. The ordinary build restores the complete circulation authoring GLB from the included packs and source fragments. Do not reapply tools/remesh-mca.py during ordinary builds; it is an offline authoring tool requiring the original v0.9.160 baseline alongside this release.

## v0.9.160: proximal maxillary artery and distal ECA correction

The proximal maxillary walls and the ECA/superficial temporal junction are
corrected on both sides. Native small branches, their attachment rings and the
distal maxillary course are retained. Six main arterial nodes change; 601 retain
their original decoded geometry. The existing loading packs and GitHub file-size
handling remain in place.

```sh
bash ./inr-anatomy.sh update ./inr-anatomy-atlas-v0.9.160.zip
```

The source comparison render and validation records are in `docs/revision160-*`.
The reconstruction is an educational wall fit, not a measured patient lumen.
Small residual seam contacts are recorded in the surface checks; this release
does not claim that every source arterial surface is free of self-contact.

## v0.9.159 GitHub file-size repair

Use the **v0.9.159 installer** included in this release. Replace any older copy
of `inr-anatomy.sh` kept beside your release ZIPs, then run:

```sh
bash ./inr-anatomy.sh update ./inr-anatomy-atlas-v0.9.159.zip
```

Retain your existing `INR_CHECKOUT` override if you use one. This imports the
release into your existing checkout, builds the local app and publishes it.
No Git LFS installation or force-push is needed.

The publisher checks staged blobs before committing. If earlier unpublished
commits contain the oversized circulation GLB, it first fetches remote main,
requires remote main to be an ancestor, and combines only the unpublished
changes into one commit containing the current staged tree. It atomically
retains the previous tip on a `backup/atlas-before-size-fix-*` branch. Published
history is retained. Diverged branches and unrelated oversized files stop with
an explanatory error. Backup branches are local and are not pushed by the
installer. Keep the backup until you have checked the published release.

The complete circulation source is now an ignored, reconstructed authoring
file. The existing lossless loading packs plus 16 MiB source fragments retain
every byte of the original source. Builds, `npm run dev`, `./anatomy.sh validate`
and `npm test` restore it automatically when missing. For direct geometry tools,
run `npm run anatomy:restore` first. Existing source edits are never overwritten
by restoration. After editing, the ordinary build refreshes packs and source
storage; `npm run anatomy:store` can also update storage explicitly. Commit the
packs, `anatomy/source-storage/` and updated manifests together. Do not force-add
the reconstructed GLB. Source editing and browser loading retain their existing
file names, geometry and behaviour.

# Neurovascular Atlas v0.9.158

This release removes the tented bilateral V4 course at the PICA origins, retaining the connected branches. The bookmark, mobile panel and progressive-loading improvements are retained. See [revision158](docs/revision158-v4-pica.md).

The retained anatomy corrects both optic canal roofs and opening transitions. The existing lesser-wing bone is reshaped locally into a longer roof and shorter floor, with a variable oval bore and smooth fitting of the adjacent ophthalmic arterial segments and nearby veins. No separate projecting collars are added.

The mandible, temporal repairs, ethmoid rollback and other anatomy from v0.9.145 are retained. Short vessel segments beside the new roofs are fitted locally; their flow projections and injection courses are updated. The optic nerves are not segmented. This is a reference-guided teaching reconstruction rather than patient CT anatomy. See docs/foramina-revision146.md for the measured geometry and scope.

## Install locally

Keep the ZIP intact beside the existing installer:

```bash
./inr-anatomy.sh local ./inr-anatomy-atlas-v0.9.158.zip
```

Open http://localhost:5173.

## Update the configured online website

```bash
./inr-anatomy.sh update ./inr-anatomy-atlas-v0.9.158.zip
```

This builds locally and publishes through the existing configured GitHub Pages workflow. Wait for the workflow to complete, then refresh the website without its old cache.

## Standalone build

Extract and run `./docker.sh restart`, or use Node 22 or later with `npm ci` and `npm run build`. Runtime anatomy is bundled. Optional authoring tools can require additional scientific Python packages.

The app retains its existing mobile interaction, loading, DSA and PICA features. Historical QA reports and comparison images are omitted from this app package. Source provenance and native source snapshots are retained for future corrections. Third-party anatomy terms remain in THIRD_PARTY_ANATOMY.md.

## Progressive loading (0.9.151)

The normal build automatically maintains lossless arterial download packs and a content-based gzip cache. Edit the complete source models as before, not generated packs. See [the loading/build notes](docs/revision151-progressive-loading.md) for ordering, validation, benchmarks and browser-test limits.

See [revision 152](docs/revision152-skull-first.md) for the revised initial loading order.

Revision 153 continues loading during touch/drag and camera damping. See [interaction pacing](docs/revision153-loading-interaction.md).

Revision 154 removes all timed loading pauses and interaction/slow-frame pacing. See [loading without timed pauses](docs/revision154-no-loading-pause.md). Earlier revision notes are historical.

Revision 155 uses the approved concise introduction in a dark app-style panel. Author background remains in About. Progress bar and measured percentage are retained. See docs/revision155-intro.md.
