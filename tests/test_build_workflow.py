import json
from pathlib import Path

import test_workflow
import unittest
from workflow import Project
from project_ops import build, status, record_check, package, file_hash


class BuildWorkflow(unittest.TestCase):
    setUp = test_workflow.Contracts.setUp
    edit = test_workflow.Contracts.edit
    def fake_exports(self):
        p=Project(self.root)
        request=build(p)
        jobs=json.loads(Path(request['manifest']).read_text())['jobs']
        for j in jobs:
            artifacts=[]
            for a in j['outputs']:
                dest=self.root/a['path']
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(b'synthetic export for runner tests, not CAD')
                artifacts.append({'path':str(dest),'format':a['format'],'sha256':file_hash(dest)})
            dest=self.root/j['receipt'];dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(json.dumps({'model_fingerprint':j['model_fingerprint'],'artifacts':artifacts}))
        return p

    def test_unrelated_failure_does_not_block_model(self):
        spec=json.loads((self.root/'project.json').read_text())
        spec['facts']['unrelated']={'value':0,'unit':'mm','status':'documented','source':'test'}
        spec['contracts'].append({'id':'unrelated_failure','left':'unrelated','right':'minimum_height','tolerance':'tolerance','relation':'ge'})
        (self.root/'project.json').write_text(json.dumps(spec))
        self.assertTrue(Project(self.root).generate('coupon')['source'])

    def test_current_outputs_and_review_required_for_package(self):
        p=self.fake_exports()
        self.assertEqual(status(p)['models']['coupon'],'exported')
        with self.assertRaises(ValueError): package(p,'v1')
        record_check(p,'practical_review','pass','Synthetic test only')
        release=package(p,'v1')
        self.assertTrue((Path(release['package'])/'manifest.json').exists())
        with self.assertRaises(ValueError): package(p,'v1')
        self.edit('width',value=15)
        self.assertEqual(status(Project(self.root))['models']['coupon'],'build_required')
        self.assertEqual(status(Project(self.root))['checks']['practical_review'],'open')

    def test_tampered_output_is_not_current(self):
        p=self.fake_exports()
        (p.build_root/'exports/coupon/coupon.stl').write_bytes(b'tampered')
        self.assertEqual(status(p)['models']['coupon'],'build_required')

    def test_prototype_can_package_assumptions_release_cannot(self):
        self.edit('height',status='assumed')
        p=self.fake_exports()
        record_check(p,'practical_review','pass','Synthetic inspection')
        self.assertEqual(package(p,'draft')['assumptions'],['height'])
        with self.assertRaises(ValueError): package(p,'production','release')

    def test_protected_paths_are_never_build_output(self):
        spec=json.loads((self.root/'project.json').read_text())
        spec['build_directory']='deliverables/finished'
        (self.root/'project.json').write_text(json.dumps(spec))
        with self.assertRaises(ValueError): Project(self.root)

    def test_package_carries_registry_bom_and_editable_source(self):
        spec=json.loads((self.root/'project.json').read_text())
        spec['assembly_model']='coupon'
        (self.root/'project.json').write_text(json.dumps(spec))
        p=self.fake_exports()
        receipt=p.build_root/'receipts/coupon.json'
        value=json.loads(receipt.read_text())
        value['assembly_registry']={'bom':[{'id':'support','quantity':2}]}
        receipt.write_text(json.dumps(value))
        record_check(p,'practical_review','pass','Synthetic check')
        result=Path(package(p,'v1')['package'])
        self.assertEqual(json.loads((result/'bill-of-materials.json').read_text())[0]['quantity'],2)
        self.assertTrue((result/'source/cad/coupon.py.tpl').exists())
        self.assertTrue((result/'source/workflow.py').exists())

    def test_selected_model_includes_prerequisites(self):
        spec=json.loads((self.root/'project.json').read_text())
        spec['models']['assembly']={**spec['models']['coupon'],'depends_on':['coupon']}
        (self.root/'project.json').write_text(json.dumps(spec))
        request=build(Project(self.root),['assembly'])
        jobs=json.loads(Path(request['manifest']).read_text())['jobs']
        self.assertEqual([j['id'] for j in jobs],['coupon','assembly'])
        self.assertIn('build/exports/coupon/coupon.step',jobs[1]['dependencies'][0].replace('\\','/'))

