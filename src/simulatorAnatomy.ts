import type { AnatomyManifest, Structure } from './types.ts';

type ImportedStructure = { id: string; name: string; node: string; file: string };
type ImportIndex = {
  schema: number;
  release: string;
  sourceSimulator: string;
  vertebralTrim?: { hiddenSegments: string[] };
  structures: ImportedStructure[];
  packs: { file: string; stage: number; ids: string[]; sha256: string; bytes: number }[];
};

const unresolvedId = 'sim.vessel.unresolved';

export async function loadSimulatorAnatomy(manifest: AnatomyManifest): Promise<AnatomyManifest> {
  const response = await fetch(`${import.meta.env.BASE_URL}anatomy/simulator-anatomy/index.json?v=${manifest.release}`, { cache: 'no-cache' });
  if (!response.ok) throw new Error('Could not load the imported simulator anatomy.');
  return applySimulatorAnatomy(manifest, await response.json());
}

// The same bindings are used by browser startup and the public full catalogue.
export function applySimulatorAnatomy(manifest: AnatomyManifest, imported: ImportIndex): AnatomyManifest {
  if (imported.schema !== 1 || imported.release !== manifest.release) {
    throw new Error('Imported anatomy does not match this atlas release.');
  }

  const nodes = new Map(imported.structures.map(row => [row.id, row]));
  const originals = new Map(manifest.structures.map(row => [row.id, row]));
  const loaded = new Set<string>();
  if (nodes.size !== imported.structures.length) throw new Error('Duplicate imported vessel ID.');
  const packs = imported.packs.map(pack => {
    if (!/^simulator-anatomy\/[0-4]-arteries-[a-f0-9]{20}\.glb$/.test(pack.file)
        || !Number.isInteger(pack.stage) || pack.stage < 0 || pack.stage > 4
        || !/^[a-f0-9]{64}$/.test(pack.sha256) || !Number.isSafeInteger(pack.bytes) || pack.bytes <= 0) {
      throw new Error('Invalid imported artery pack.');
    }
    for (const id of pack.ids) {
      if (loaded.has(id) || nodes.get(id)?.file !== pack.file) throw new Error('Invalid imported vessel binding.');
      loaded.add(id);
    }
    return { file: pack.file, stage: pack.stage, ids: pack.ids };
  });
  if (loaded.size !== nodes.size) throw new Error('Missing imported vessel pack.');

  for (const [id, row] of nodes) {
    if (id === unresolvedId) continue;
    const existing = originals.get(id);
    if (!existing?.asset || existing.system !== 'artery' || existing.name !== row.name || existing.asset.node !== row.node) {
      throw new Error('Imported vessel does not match its atlas ID and name.');
    }
  }

  const belowCut = new Set(imported.vertebralTrim?.hiddenSegments ?? []);
  for (const id of belowCut) if (nodes.has(id) || !originals.get(id)?.asset || !/^artery\.posterior\.vertebral_(left|right)\.segment\.v1$/.test(id)) {
    throw new Error('Invalid suppressed vertebral segment');
  }

  // Keep the atlas hierarchy, including the searchable names of arteries
  // absent from the simulator. Only the imported geometry is published.
  const structures = manifest.structures.map(row => {
    if (row.system !== 'artery' || !row.asset) return row;
    const replacement = nodes.get(row.id);
    if (!replacement) return belowCut.has(row.id) ? { ...row, asset: undefined,
      description: [row.description, 'This segment is below the atlas cut level and is not displayed in 3D.'].filter(Boolean).join('\n\n'),
    } : { ...row, asset: undefined };
    return { ...row, asset: { file: replacement.file, node: replacement.node } };
  });

  const unresolved = nodes.get(unresolvedId);
  if (unresolved) {
    const root = originals.get('artery');
    if (!root) throw new Error('Atlas arterial root missing.');
    const row: Structure = {
      ...root,
      id: unresolvedId,
      name: unresolved.name,
      parent: root.id,
      children: [],
      kind: 'structure',
      aliases: [],
      asset: { file: unresolved.file, node: unresolved.node },
      description: 'Imported vessel wall whose individual segment cannot be assigned confidently.',
    };
    structures.push(row);
    const i = structures.findIndex(s => s.id === root.id);
    structures[i] = { ...root, children: [...root.children, row.id] };
  }

  const usedFiles = new Set(structures.flatMap(s => s.asset ? [s.asset.file] : []));
  const retain = <T,>(values: Record<string, T> | undefined) => Object.fromEntries(Object.entries(values ?? {}).filter(([file]) => usedFiles.has(file)));
  return {
    ...manifest,
    structures,
    loadingPacks: packs,
    assetRevisions: { ...retain(manifest.assetRevisions), ...Object.fromEntries(imported.packs.map(p => [p.file, p.sha256.slice(0, 20)])) },
    assetByteSizes: { ...retain(manifest.assetByteSizes), ...Object.fromEntries(imported.packs.map(p => [p.file, p.bytes])) },
  };
}
