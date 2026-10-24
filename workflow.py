"""Dependency-free source-of-truth and contract runner. CAD executes through MCP."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import shutil
from string import Template


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    tmp.replace(path)


def local(root, relative):
    path = (root/relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes project: '+relative)
    return path


class Project:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.spec = read(self.root/'project.json')
        s = self.spec
        if s.get('schema_version') != 1 or not isinstance(s.get('contracts'),list) or not isinstance(s.get('facts'),dict):
            raise ValueError('Version 1 requires a facts object and contracts array')
        self.defs = {**s['facts'], **s.get('derived',{})}
        if len(self.defs) != len(s['facts'])+len(s.get('derived',{})):
            raise ValueError('Duplicate fact/derived ID')
        self.build_root = local(self.root, s.get('build_directory','artifacts'))
        if any(self.build_root.is_relative_to(local(self.root,p)) for p in s.get('project',{}).get('protected_paths',['deliverables'])):
            raise ValueError('Build directory overlaps a protected path')
        self.engine = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        for name in s.get('models',{}):
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',name):
                raise ValueError('Unsafe model ID')
        # Validate all declarations, even those not currently consumed by a check.
        for name in self.defs:
            self.resolve(name)
        seen=set()
        for c in s['contracts']:
            if c['id'] in seen or c['relation'] not in ('eq','ge','le'):
                raise ValueError('Duplicate contract ID or unknown relation')
            seen.add(c['id'])
            a,b,t=[self.resolve(c[k]) for k in ('left','right','tolerance')]
            if len({a['unit'],b['unit'],t['unit']}) != 1 or t['value']<0:
                raise ValueError('Contract unit mismatch or negative tolerance: '+c['id'])

    def resolve(self, name, trail=()):
        if name in trail:
            raise ValueError('Cyclic derivation: '+' -> '.join((*trail,name)))
        if name not in self.defs:
            raise ValueError('Unknown fact: '+name)
        d=self.defs[name]
        if name in self.spec['facts']:
            value=d['value']
            if type(value) not in (int,float) or not math.isfinite(value):
                raise ValueError('Finite numeric fact required: '+name)
            if not isinstance(d['unit'],str) or not d['unit'].strip() or d['status'] not in ('documented','assumed') or not d.get('source'):
                raise ValueError('Fact needs recognized unit, status and source: '+name)
            if d['unit']=='count' and (value<0 or value!=int(value)):
                raise ValueError('Count must be a nonnegative integer')
            return dict(value=value,unit=d['unit'],leaves={name:d},assumptions=[name] if d['status']=='assumed' else [])
        op,args=d['op'],d['args']
        if op not in ('sum','sub','min','max') or not args or (op=='sub' and len(args)!=2):
            raise ValueError('Invalid derived operation: '+name)
        children=[self.resolve(arg,(*trail,name)) for arg in args]
        if len({c['unit'] for c in children})!=1:
            raise ValueError('Mixed units in '+name)
        values=[c['value'] for c in children]
        value={'sum':sum,'sub':lambda v:v[0]-v[1],'min':min,'max':max}[op](values)
        if not math.isfinite(value):
            raise ValueError('Nonfinite derived value')
        return dict(value=value,unit=children[0]['unit'],
                    leaves={k:v for c in children for k,v in c['leaves'].items()},
                    assumptions=sorted({a for c in children for a in c['assumptions']}))

    def contract(self, c, stage='layout'):
        resolved={k:self.resolve(c[k]) for k in ('left','right','tolerance')}
        fp=digest({'contract':c,'resolved':resolved,'engine':self.engine})
        a,b,t=[resolved[k]['value'] for k in ('left','right','tolerance')]
        assumptions=sorted({a for r in resolved.values() for a in r['assumptions']})
        passed={'eq':abs(a-b)<=t,'ge':a+t>=b,'le':a-t<=b}[c['relation']]
        return dict(id=c['id'],fingerprint=fp,status='blocked' if assumptions and stage=='release' else 'fail' if not passed else 'provisional' if assumptions else 'pass',
                    observed=a,required=b,unit=resolved['left']['unit'],assumptions=assumptions,
                    dependencies=sorted({k for r in resolved.values() for k in r['leaves']}))

    def model(self, name, trail=()):
        if name in trail: raise ValueError('Cyclic model dependencies')
        m=self.spec['models'][name]
        params={key:self.resolve(ref) for key,ref in m['parameters'].items()}
        if any(v['unit']!=m['units'][k] for k,v in params.items()):
            raise ValueError('CAD parameter unit mismatch')
        source=local(self.root,m['template']).read_text(encoding='utf-8')
        template=Template(source)
        if not template.is_valid() or set(template.get_identifiers())!=set(params):
            raise ValueError('CAD template placeholders must match declared parameters')
        fingerprint=digest({'definition':m,'parameters':params,'template':source,'prerequisites':{n:self.model(n,(*trail,name))['fingerprint'] for n in m.get('depends_on',[])},'inputs':{f:hashlib.sha256(local(self.root,f).read_bytes()).hexdigest() for f in m.get('inputs',[])},'engine':self.engine})
        return dict(fingerprint=fingerprint,parameters=params,source=source)

    def plan(self):
        cache_path=self.build_root/'contract_cache.json'
        cache=read(cache_path) if cache_path.exists() else {}
        rows=[]
        for c in self.spec['contracts']:
            current=self.contract(c)
            previous=cache.get(c['id'])
            current['action']='reuse' if previous==current else 'run'
            rows.append(current)
        models={}
        for name in self.spec.get('models',{}):
            current=self.model(name)
            manifest=self.build_root/'generated'/name/'manifest.json'
            prior=read(manifest) if manifest.exists() else {}
            script=manifest.parent/'model.py'
            valid=(prior.get('fingerprint')==current['fingerprint'] and script.exists()
                   and prior.get('source_sha256')==hashlib.sha256(script.read_bytes()).hexdigest())
            models[name]={'fingerprint':current['fingerprint'],'action':'reuse_source' if valid else 'generate_source',
                          'cad_status':'not_verified_by_contract_runner'}
        return {'contracts':rows,'models':models}

    def check(self, stage='layout'):
        plan=self.plan()
        if stage=='release':
            plan['contracts']=[self.contract(c,stage) for c in self.spec['contracts']]
        save(self.build_root/'contract_cache.json',
             {r['id']:{k:v for k,v in r.items() if k!='action'} for r in plan['contracts']})
        report={'status':'pass' if all(r['status'] in ('pass','provisional') for r in plan['contracts']) else 'not_ready',
                'scope':'Declared numeric interfaces only; not manufacturing release approval',
                'manual_checks':self.spec.get('manual_checks',[]), **plan}
        save(self.build_root/'contracts.json',report)
        return report

    def generate(self, name):
        model=self.model(name)
        selected=self.spec['models'][name].get('contracts')
        leaves={leaf for p in model['parameters'].values() for leaf in p['leaves']}
        relevant=[c for c in self.spec['contracts'] if c['id'] in selected] if selected is not None else [
            c for c in self.spec['contracts'] if leaves.intersection(self.contract(c)['dependencies'])]
        failures=[self.contract(c) for c in relevant if self.contract(c)['status']=='fail']
        if failures:
            raise ValueError('Affected interface contracts failed: '+','.join(c['id'] for c in failures))
        # Layout proceeds with explicit assumptions. Release remains independently gated.
        self.check()
        out=self.build_root/'generated'/name
        out.mkdir(parents=True,exist_ok=True)
        source='# Generated from project.json. Do not edit; run through build123d MCP.\n'+Template(model['source']).substitute(
            {k:repr(v['value']) for k,v in model['parameters'].items()})
        (out/'model.py').write_text(source,encoding='utf-8')
        manifest={'fingerprint':model['fingerprint'],'source_sha256':hashlib.sha256((out/'model.py').read_bytes()).hexdigest(),
                  'parameters':model['parameters'],'state':'source_generated_not_CAD_verified',
                  'assumptions':sorted({a for p in model['parameters'].values() for a in p['assumptions']})}
        save(out/'manifest.json',manifest)
        return {'source':str(out/'model.py'),**manifest}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path(__file__).parent)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('plan');sub.add_parser('status')
    p=sub.add_parser('check');p.add_argument('--stage',choices=['layout','release'],default='layout')
    p=sub.add_parser('build');p.add_argument('--target',action='append')
    p=sub.add_parser('package');p.add_argument('version');p.add_argument('--stage',choices=['prototype','release'],default='prototype')
    p=sub.add_parser('record-check');p.add_argument('id');p.add_argument('outcome',choices=['pass','fail','unknown']);p.add_argument('--note',required=True)
    p=sub.add_parser('generate');p.add_argument('model')
    p=sub.add_parser('init');p.add_argument('destination',type=Path)
    args=parser.parse_args()
    try:
        if args.command=='init':
            if args.destination.exists(): raise ValueError('Destination already exists; refusing overwrite')
            if args.destination.resolve().is_relative_to(Path(__file__).parent.resolve()):
                raise ValueError('Destination must be outside the template directory')
            shutil.copytree(Path(__file__).parent,args.destination,ignore=shutil.ignore_patterns('artifacts','build','deliverables','__pycache__','.git','.venv','.github','build-request.json','*.log'))
            save(args.destination/'template-origin.json', {'schema':'cad-template-origin/1','workflow_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
            print('Created '+str(args.destination.resolve()));return
        project=Project(args.root)
        import project_ops
        if args.command=='status': result=project_ops.status(project)
        elif args.command=='build': result=project_ops.build(project,args.target)
        elif args.command=='package': result=project_ops.package(project,args.version,args.stage)
        elif args.command=='record-check': result=project_ops.record_check(project,args.id,args.outcome,args.note)
        elif args.command=='check': result=project.check(args.stage)
        else: result=project.generate(args.model) if args.command=='generate' else project.plan()
        print(json.dumps(result,indent=2))
        if args.command=='check' and result['status']!='pass': raise SystemExit(1)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        parser.exit(2,str(exc)+'\n')


if __name__=='__main__': main()
