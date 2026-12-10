# Anatomy mesh reduction, v0.9.176

Native mesh payload: 135.15 MB to 117.86 MB (12.8% reduction).

25% target met: False.

| Mesh | Before MB | After MB | Reduction |
|---|---:|---:|---:|
| brain-context.glb | 27.19 | 22.79 | 16.2% |
| complete-anastomoses.glb | 8.34 | 8.34 | 0.0% |
| complete-circulation.glb | 72.95 | 60.50 | 17.1% |
| craniofacial.glb | 8.14 | 7.70 | 5.3% |
| venous.glb | 18.53 | 18.53 | 0.0% |

The joined cerebral wall and both ECA trees remain closed, manifold and consistently oriented. All 181 brain anchor bindings pass validation against the actual decoded geometry. Original geometry is retained for rejected candidates and for 25 sections requiring their original resolution at shared joins.

Surface error is checked bidirectionally at sampled vertices and face centres, with arterial limits up to 0.03 mm, stricter limits for small vessels, brain limits of 0.04 mm and skull limits of 0.025 mm. These are measured sample bounds, not an exhaustive Hausdorff proof. Each simplified closed contrast proxy must retain volume within 1%.

Before-and-after renders are included. Venous and potential-anastomosis geometry is unchanged. Native mesh size and the complete release ZIP size are separate measurements.
