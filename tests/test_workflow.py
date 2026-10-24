import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workflow import Project

class Contracts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)/'project'
        shutil.copytree(Path(__file__).resolve().parents[1], self.root,
                        ignore=shutil.ignore_patterns('.git','.venv','artifacts','build','deliverables','__pycache__'))
    def edit(self, name, **changes):
        p=self.root/'project.json'; s=json.loads(p.read_text())
        s['facts'][name].update(changes); p.write_text(json.dumps(s))
    def test_reuse_and_affected_dependencies(self):
        Project(self.root).generate('coupon')
        self.assertEqual(Project(self.root).plan()['contracts'][0]['action'],'reuse')
        self.edit('width',value=20)
        p=Project(self.root).plan()
        self.assertEqual(p['contracts'][0]['action'],'reuse')
        self.assertEqual(p['models']['coupon']['action'],'generate_source')
    def test_failure_blocks_source(self):
        self.edit('height',value=0)
        self.assertEqual(Project(self.root).check()['status'],'not_ready')
        with self.assertRaises(ValueError): Project(self.root).generate('coupon')
    def test_assumptions_allow_layout_but_block_release(self):
        self.edit('height',status='assumed')
        self.assertEqual(Project(self.root).check()['contracts'][0]['status'],'provisional')
        self.assertEqual(Project(self.root).check('release')['contracts'][0]['status'],'blocked')
        self.assertEqual(Project(self.root).generate('coupon')['assumptions'],['height'])
    def test_units_rejected(self):
        self.edit('height',unit='g')
        with self.assertRaises(ValueError): Project(self.root)
    def test_tampered_source(self):
        Project(self.root).generate('coupon')
        (self.root/'build/generated/coupon/model.py').write_text('changed')
        self.assertEqual(Project(self.root).plan()['models']['coupon']['action'],'generate_source')
    def test_init_does_not_copy_git_or_results(self):
        (self.root/'.git').mkdir(); (self.root/'artifacts').mkdir()
        dest=Path(self.temp.name)/'new'
        subprocess.run([sys.executable,str(self.root/'workflow.py'),'init',str(dest)],check=True,capture_output=True)
        self.assertFalse((dest/'.git').exists());self.assertFalse((dest/'artifacts').exists())
        self.assertEqual(Project(dest).check()['status'],'pass')

if __name__=='__main__': unittest.main()
