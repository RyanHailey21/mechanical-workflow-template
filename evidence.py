"""Project-side receipt integrity and explicit component comparison; no CAD imports."""
import hashlib
import json
import math
from pathlib import Path


def verify_report(path):
    path=Path(path).resolve()
    report=json.loads(path.read_text(encoding='utf-8'))
    evidence=report['evidence']
    if evidence['schema']!='cad-evidence/1' or evidence['status']!='pass':
        raise ValueError('Evidence is unsupported, incomplete or failed')
    for group in ('inputs','artifacts'):
        seen=set()
        for item in evidence[group]:
            key=(item['id'],item['path'])
            if key in seen: raise ValueError('Duplicate evidence artifact')
            seen.add(key)
            target=(path.parent/item['path']).resolve()
            if Path(item['path']).is_absolute() or not target.is_relative_to(path.parent):
                raise ValueError('Artifact escapes job directory')
            if hashlib.sha256(target.read_bytes()).hexdigest()!=item['sha256']:
                raise ValueError('Artifact changed: '+item['path'])
    return report


def compare_components(expected, observed, identity_map, tolerance=1e-6):
    """Map producer IDs to unique consumer labels. Compare world bounds, not pose matrices.

    STEP import can bake transforms into shape geometry. These metrics do not prove
    internal frames, assembly constraints, chirality or complete geometric equivalence.
    """
    if not math.isfinite(tolerance) or tolerance<0: raise ValueError('Invalid tolerance')
    a={x['id']:x for x in expected}; b={x['label']:x for x in observed}
    if len(a)!=len(expected) or len(b)!=len(observed): raise ValueError('Ambiguous identity')
    if set(a)!=set(identity_map) or set(b)!=set(identity_map.values()) or len(a)!=len(b):
        raise ValueError('Component count or identity mismatch')
    for name,label in identity_map.items():
        x,y=a[name],b[label]
        if not x['valid'] or not y['valid'] or x['solids']!=y['solids']:
            raise ValueError('Invalid shape or solid-count mismatch: '+name)
        if len(x['bounds'])!=6 or len(y['bounds'])!=6: raise ValueError('Invalid bounds')
        for left,right in zip([x['volume_mm3'],*x['bounds']],[y['volume_mm3'],*y['bounds']]):
            if not math.isfinite(left) or not math.isfinite(right) or not math.isclose(left,right,rel_tol=1e-8,abs_tol=tolerance):
                raise ValueError('Component metrics differ: '+name)
    return {'status':'pass','identity_map':identity_map,
            'scope':'Explicit identities, validity, solid counts, volume and world bounds; not internal frames or assembly solving'}
