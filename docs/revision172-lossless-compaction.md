# Lossless storage compaction

This release removes inactive accessors and obsolete binary payloads from the brain, skull, venous and potential-anastomosis containers. No further decimation or quantisation is applied. Every live compressed accessor stream, component format, triangle order, node transform and material is preserved. The arterial container remains byte-identical, including the ECA and all recent ICA/ACA/MCA/posterior work.

Container checksums and their brain-registration, surface-anchor and course bindings are refreshed because the file layouts change. The original registration transform, numerical surface anchors, vessel courses, contrast surfaces and catalogue relationships remain unchanged. The authoring tool is `tools/compact172.py`; proof and validation results are recorded alongside this document.
