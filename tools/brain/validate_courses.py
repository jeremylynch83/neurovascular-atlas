"""Build-time standard-library checks for vessel course authoring contracts."""
import hashlib, json
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MODES = {'dural-attachment','dural-free-edge','bony-groove','cisternal','pial','opercular','insular','sulcal','surface-vein','bridging','deep-venous','subependymal','penetrating','choroidal'}

def validate_targets(c, rows):
    """Bone is a reference only for an explicitly dural or bony course."""
    for k in c['targetStructureIds']:
        assert k in rows and rows[k].get('asset') and rows[k]['system'] in {'brain','bone'}
    for segment in c['segments']:
        for k in segment['targetStructureIds']:
            assert k in rows
            if rows[k]['system'] == 'bone':
                assert segment['mode'] in {'bony-groove','dural-attachment'}
    for k in c.get('referenceStructureIds', []):
        assert k in rows and (rows[k].get('asset') or rows[k].get('landmark'))

def validate_segments(c, rows, source_cache=None):
    """Bound segments may use distinct targets, with complete source-path coverage."""
    source_cache = {} if source_cache is None else source_cache
    targets, stations = set(), set()
    by_path = {}
    for i, segment in enumerate(c['segments']):
        assert segment['order'] == i and segment['mode'] in MODES
        assert segment['constraints']['allowTissueEntry'] == (segment['mode'] == 'penetrating')
        assert segment['constraints']['avoidAtlasCutFaces'] and segment['constraints']['preserveJoinedAttachments']
        assert segment['constraints']['wallClearance'] == 'radius-aware'
        assert set(segment['targetStructureIds']) <= set(c['targetStructureIds'])
        assert set(segment['stationIds']) <= set(c['stationIds'])
        assert segment['stationIds'] == [s for s in c['stationIds'] if s in segment['stationIds']]
        targets.update(segment['targetStructureIds']); stations.update(segment['stationIds'])
        if 'coursePaths' in c:
            pi = segment['pathIndex']; assert isinstance(pi, int) and 0 <= pi < len(c['coursePaths'])
            path = c['coursePaths'][pi]; source = path['source']
            assert source.startswith('anatomy/source/') and '..' not in Path(source).parts
            if source not in source_cache:
                data = json.loads((APP/source).read_text())
                source_cache[source] = {s['id']:s for s in data['structures']}
            points = source_cache[source][path['sourceStructureId']]['parts'][path['sourcePart']]['points']
            assert path['sourceStructureId'] == c['vesselId'] and path['pointCount'] == len(points)
            assert path['pointSha256'] == hashlib.sha256(json.dumps(points,separators=(',',':')).encode()).hexdigest()
            a,b = segment['pointRange']; assert isinstance(a,int) and isinstance(b,int) and 0 <= a < b < len(points)
            import math
            arc = [0.0]
            for x,y in zip(points,points[1:]): arc.append(arc[-1]+math.dist(x,y))
            assert abs(path['lengthMm']-arc[-1]) < 1e-6
            assert all(abs(x-y)<1e-6 for x,y in zip(segment['arcRangeMm'],[arc[a],arc[b]])) and len(segment['arcRangeMm']) == 2
            by_path.setdefault(pi,[]).append((a,b))
    if c['segments']:
        assert targets == set(c['targetStructureIds']) and stations == set(c['stationIds'])
    if 'coursePaths' in c:
        assert set(by_path) == set(range(len(c['coursePaths'])))
        for pi,ranges in by_path.items():
            assert ranges[0][0] == 0 and ranges[-1][1] == c['coursePaths'][pi]['pointCount']-1
            assert all(one[1] == two[0] for one,two in zip(ranges,ranges[1:]))

def validate_courses(manifest):
    if not manifest.get('vesselCourseSchemaVersion'): return []
    rows = {s['id']:s for s in manifest['structures']}
    reg = manifest['brainRegistration']
    errors, hashes, source_cache = [], {}, {}
    for s in rows.values():
        if s['system'] not in ['artery','vein'] or not s.get('asset'): continue
        # A usable working app may expose explicitly listed, unreviewed new
        # geometry before its course specification is authored. This is not
        # anatomical acceptance; all other course checks remain mandatory.
        if (not s.get('vesselCourse') and s['id'] in manifest.get('deferredCourseSpecifications', [])
                and s.get('geometryStatus') == 'authoring-checkpoint'
                and s.get('provenance', {}).get('reviewStatus') == 'awaiting-anatomical-review'
                and manifest.get('anatomicalAcceptance', '').startswith('incomplete')):
            continue
        try:
            c = s['vesselCourse']
            assert c['vesselId']==s['id'] and c['side']==s['side'] and c['geometry']==s['asset']
            assert c['registrationId']==reg['id'] and c['brainAssetSha256']==reg['registeredAssetSha256']
            file=s['asset']['file']
            if file not in hashes:hashes[file]=hashlib.sha256((APP/'public/anatomy'/file).read_bytes()).hexdigest()
            assert c['geometrySha256']==hashes[file]
            validate_targets(c, rows)
            assert all(k in rows and rows[k].get('surfaceAnchor') for k in c['stationIds'])
            assert c['radiusPolicy'] in ['preserve-delivered-profile','preserve-source-profile-with-measured-wall-deformation','reconstruct-tube-with-smoothed-source-radius','reconstruct-illustrative-tube','reconstruct-local-tubular-wall','fuse-reviewed-network-wall']
            if c['radiusPolicy']=='preserve-source-profile-with-measured-wall-deformation':
                check=c['fitting']['calibreCheck']
                assert check['method'] and len(check['ratioP05MedianP95'])==3 and check['p95AbsoluteFractionalRadiusChange']>=0
                assert c['reviewStatus'] in {'requires-anatomical-review','requires-anatomical-target'}
            if c['radiusPolicy']=='reconstruct-local-tubular-wall':
                repair=c['fitting']['revision160']
                assert repair['sourceBoundaryLoops']==repair['outputBoundaryLoops']
                assert repair['sourceBoundaryLoops']>0 and repair['rebuiltSidePorts']>0
                assert repair['illustrativeRadiusMm']>0 and repair['measuredPatientProfile'] is False
                assert repair['retainedDistalCutS']<0
                assert c['reviewStatus']=='requires-anatomical-review'
            if c['radiusPolicy']=='reconstruct-tube-with-smoothed-source-radius':
                profile=c['fitting']['radiusProfile']
                assert profile['method'] and profile['node']==s['id']
                assert len(profile['tubeRadiusP05MedianP95'])==3 and all(r>0 for r in profile['tubeRadiusP05MedianP95'])
                assert profile['tubeRadiusP05MedianP95']==sorted(profile['tubeRadiusP05MedianP95'])
                assert c['meshQuality']['networkId'] and c['meshQuality']['watertightScope']=='combined exterior network wall'
                assert c['reviewStatus']=='requires-anatomical-review'
            if c['radiusPolicy']=='fuse-reviewed-network-wall':
                repair=c['fitting']['fusion168']
                assert repair['networkId'] in {'ica-aca-mca-168','eca-bilateral-174'} and repair['method']=='Boolean union of reviewed walls'
                assert repair['geometrySha256']==c['geometrySha256']
                assert c['meshQuality']['watertightScope']=='combined exterior network wall'
                assert c['meshQuality']['networkId']==repair['networkId']
                assert c['meshQuality']['individualParts']=='shared-border exterior patches'
            if c['radiusPolicy']=='reconstruct-illustrative-tube':
                profile=c['fitting']['radiusProfile']
                assert profile['method'] and profile['node']==s['id'] and profile['measuredPatientProfile'] is False
                radii=profile['tubeRadiusP05MedianP95']
                assert len(radii)==3 and all(r>0 for r in radii) and radii==sorted(radii)
                assert c['meshQuality']['watertightScope']=='individual branch exterior'
                assert c['meshQuality']['parentJoinType']=='overlapping exteriors'
                assert c['reviewStatus'] in {'requires-anatomical-review','requires-anatomical-target'}
            assert c['scope'] in ['intracranial','intracranial-and-upper-cervical','protected-baseline','potential-anastomosis','reference-corridor']
            assert c['reviewStatus'] in ['requires-anatomical-review','requires-anatomical-target','protected-baseline']
            assert bool(c['segments'])==(c['scope'] in ['intracranial','intracranial-and-upper-cervical'])
            assert not c['missingTargets'] or c['reviewStatus']=='requires-anatomical-target'
            validate_segments(c, rows, source_cache)
            a=c['attachments']
            assert a['parentId']==s['parent']
            for r in a['incoming']+a['outgoing']:
                assert r in manifest['relationships'] and r['from'] in rows and r['to'] in rows
        except (AssertionError,KeyError,ValueError,TypeError,IndexError,OSError) as e: errors.append(f'{s["id"]}: invalid vessel course specification {e}')
    export=APP/'public/anatomy/vessel-courses.json'
    if not export.is_file():
        errors.append('Missing vessel course export')
    else:
        data=json.loads(export.read_text())
        embedded={s['id']:s['vesselCourse'] for s in rows.values() if s.get('vesselCourse')}
        exported={c['vesselId']:c for c in data['courses']}
        if embedded!=exported:errors.append('Vessel course export differs from catalogue')
        if data['brainRegistration']!=reg:errors.append('Vessel course export has stale brain registration')
    return errors
