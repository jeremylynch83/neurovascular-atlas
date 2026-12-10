# Conservative mesh and storage optimisation

The joined arterial exterior and closed per-part contrast surfaces use topology-preserving decimation. Named patch borders stay fixed. Both directions are checked using vertices and face centres, with a 0.002 mm allowance for the reduced perforators and 0.015 mm for other parts. Candidates exceeding 1.5 times that allowance in the sampled checks are rejected in favour of the original surface. These sampled checks do not constitute an exhaustive Hausdorff-distance guarantee.

Unused historical GLB accessors and compressed payloads are removed. Live unchanged meshes retain their compressed data exactly. Current editable anatomy remains available through the lossless source-restoration system. Historical NPZ authoring checkpoints are available in the previous full-detail v0.9.170 release and are omitted from this package, together with temporary optimisation caches. The normal application build does not need them.

The optimisation is validated against the previous release for branch retention, catalogue connections, joined surface closure, topology and contrast-selection behaviour. Exact results appear in the accompanying JSON reports.
