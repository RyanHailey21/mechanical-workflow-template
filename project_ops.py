"""Project policy and packaging. No CAD kernel, background service or automatic audits."""
import json
import shutil
from pathlib import Path

from workflow import local, read, save
import hashlib


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def model_receipt(project, name):
    path=project.build_root/'receipts'/f'{name}.json'
    if not path.exists():
        return None
    report=read(path)
    if report.get('model_fingerprint')!=project.model(name)['fingerprint']:
        return None
    expected=project.spec['models'][name].get('formats',['step','stl'])
    artifacts=report.get('artifacts',[])
    if len(artifacts)!=len(expected) or {a['format'] for a in artifacts}!=set(expected):
        return None
    for artifact in artifacts:
        path=local(project.root,artifact['path'])
        if not path.is_relative_to(project.build_root) or not path.is_file() or file_hash(path)!=artifact['sha256']:
            return None
    return report


def check_fingerprint(project, check):
    from workflow import digest
    return digest({n:project.model(n)['fingerprint'] for n in check.get('models',project.spec['models'])})


def status(project):
    models={n:('exported' if model_receipt(project,n) else 'build_required') for n in project.spec.get('models',{})}
    recorded=read(project.build_root/'manual_checks.json') if (project.build_root/'manual_checks.json').exists() else {}
    checks={}
    for c in project.spec.get('manual_checks',[]):
        prior=recorded.get(c['id'],{})
        checks[c['id']]=prior.get('status','open') if prior.get('fingerprint')==check_fingerprint(project,c) else 'open'
    pending=[n for n,s in models.items() if s=='build_required']
    open_checks=[c['id'] for c in project.spec.get('manual_checks',[]) if c.get('required',True) and checks[c['id']]!='pass' and project.spec['project'].get('mode','prototype') in c.get('stages',['prototype','release'])]
    return {'project':project.spec['project']['name'],'mode':project.spec['project'].get('mode','prototype'),
            'models':models,'checks':checks,
            'next_action':{'build':pending} if pending else {'review':open_checks} if open_checks else {'package':'ready_for_requested_stage'},
            'scope':'Derived from current files; physical results are separate'}


def build(project, targets=None):
    targets=targets or list(project.spec['models'])
    if any(n not in project.spec['models'] for n in targets):
        raise ValueError('Unknown model target')
    ordered=[]
    def visit(name, trail=()):
        if name in trail: raise ValueError('Cyclic model dependencies')
        for dep in project.spec['models'][name].get('depends_on',[]): visit(dep,(*trail,name))
        if name not in ordered: ordered.append(name)
    for name in targets: visit(name)
    jobs=[]
    for name in ordered:
        m=project.spec['models'][name]
        if project.plan()['models'][name]['action']=='generate_source':
            project.generate(name)
        generated=project.build_root/'generated'/name/'model.py'
        jobs.append({'id':name,'source':str(generated.relative_to(project.root)),
                     'model_fingerprint':project.model(name)['fingerprint'],
                     'result_name':m.get('result_name',name),
                     'depends_on':m.get('depends_on',[]),
                     'dependencies':m.get('inputs',[])+[str((project.build_root/'exports'/dep/f'{dep}.{fmt}').relative_to(project.root)) for dep in m.get('depends_on',[]) for fmt in project.spec['models'][dep].get('formats',['step','stl'])],
                     'assembly':bool(m.get('assembly',False)),
                     'outputs':[{'format':fmt,'path':str((project.build_root/'exports'/name/f'{name}.{fmt}').relative_to(project.root))}
                                for fmt in m.get('formats',['step','stl'])],
                     'receipt':str((project.build_root/'receipts'/f'{name}.json').relative_to(project.root))})
    manifest=project.root/'build-request.json'
    save(manifest,{'schema':'cad-build/1','jobs':jobs})
    return {'manifest':str(manifest),'next_tool':'build_project','arguments':{'manifest_path':str(manifest)},
            'scope':'Source generation only. MCP runs CAD; unchanged exports are reused.'}


def record_check(project, check_id, outcome, note):
    checks={c['id']:c for c in project.spec.get('manual_checks',[])}
    if check_id not in checks or outcome not in ('pass','fail','unknown') or not note.strip():
        raise ValueError('Known check, pass/fail/unknown outcome and evidence note required')
    path=project.build_root/'manual_checks.json'
    records=read(path) if path.exists() else {}
    records[check_id]={'status':outcome,'note':note,'fingerprint':check_fingerprint(project,checks[check_id])}
    save(path,records)
    return records[check_id]


def package(project, version, stage='prototype'):
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',version) or version in ('.','..'):
        raise ValueError('Use a simple release version')
    if stage not in ('prototype','release'):
        raise ValueError('Unknown package stage')
    state=status(project)
    if any(v!='exported' for v in state['models'].values()):
        raise ValueError('Build missing or stale models before packaging')
    for c in project.spec.get('manual_checks',[]):
        if c.get('required',True) and stage in c.get('stages',['prototype','release']) and state['checks'][c['id']]!='pass':
            raise ValueError('Required practical check is incomplete: '+c['id'])
    contracts=[project.contract(c,'release' if stage=='release' else 'layout') for c in project.spec['contracts']]
    if any(c['status'] in ('fail','blocked') for c in contracts):
        raise ValueError('Package-stage numeric requirements unresolved')
    assumptions=sorted({a for n in state['models'] for p in project.model(n)['parameters'].values() for a in p['assumptions']})
    if stage=='release' and assumptions:
        raise ValueError('Release model dimensions remain assumed: '+','.join(assumptions))
    dest=local(project.root,'deliverables/'+version)
    if dest.exists():
        raise ValueError('Published package already exists; choose a new version')
    # Prepare off to the side, then publish the directory only after every copy succeeds.
    import tempfile
    staging=Path(tempfile.mkdtemp(prefix='package-',dir=project.build_root))
    try:
        inventory=[]
        for name in state['models']:
            for artifact in model_receipt(project,name)['artifacts']:
                source=Path(artifact['path'])
                if not source.is_absolute(): source=project.root/source
                target=staging/name/source.name
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,target)
                inventory.append({'model':name,'path':str(target.relative_to(staging)),'sha256':file_hash(target),
                                  'quantity':project.spec['models'][name].get('quantity',1),
                                  'orientation':project.spec['models'][name].get('orientation','unspecified')})
        for rel in project.spec.get('package_documents',[]):
            source=local(project.root,rel)
            target=staging/'documents'/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
        assembly_model=project.spec.get('assembly_model')
        if assembly_model:
            registry=model_receipt(project,assembly_model).get('assembly_registry')
            if not registry:
                raise ValueError('Declared assembly lacks its registry receipt')
            save(staging/'bill-of-materials.json',registry['bom'])
            save(staging/'assembly-registry.json',registry)
        # Editable sources and declared supplier inputs accompany the immutable exports.
        source_files={'project.json',*project.spec.get('package_documents',[])}
        source_files.update(f for f in ('README.md','AGENTS.md','requirements.md','servers.json') if (project.root/f).exists())
        for definition in project.spec['models'].values():
            source_files.add(definition['template'])
            source_files.update(definition.get('inputs',[]))
        for rel in source_files:
            src=local(project.root,rel)
            target=staging/'source'/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,target)
        for filename in ('workflow.py','project_ops.py'):
            shutil.copyfile(Path(__file__).parent/filename,staging/'source'/filename)
        save(staging/'manifest.json',{'stage':stage,'version':version,'artifacts':inventory,
                                     'assumptions':assumptions,'checks':state['checks'],
                                     'scope':'Design package; physical validation is not implied'})
        save(staging/'project-snapshot.json',project.spec)
        (staging/'README.md').write_text(
            '# '+project.spec['project']['name']+'\n\n'+stage+' design package. See manifest.json for quantities, orientations and assumptions. Physical results are separate.\n',
            encoding='utf-8')
        dest.parent.mkdir(parents=True,exist_ok=True)
        staging.rename(dest)
    finally:
        if staging.exists(): shutil.rmtree(staging)
    return {'package':str(dest),'stage':stage,'artifacts':len(inventory),'assumptions':assumptions}

