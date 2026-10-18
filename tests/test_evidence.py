import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence import verify_report, compare_components

class Evidence(unittest.TestCase):
    def test_hash_and_unknown(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t); p=r/'part.step';p.write_bytes(b'fixture')
            value={'evidence':{'schema':'cad-evidence/1','status':'pass','inputs':[{'id':'p','path':'part.step','sha256':hashlib.sha256(p.read_bytes()).hexdigest()}],'artifacts':[]}}
            report=r/'report.json';report.write_text(json.dumps(value))
            verify_report(report)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError): verify_report(report)
            value['evidence']['status']='unknown';report.write_text(json.dumps(value))
            with self.assertRaises(ValueError): verify_report(report)
    def test_identity_and_metrics(self):
        part={'id':'part','label':'Imported','valid':True,'solids':1,'volume_mm3':2,'bounds':[0,0,0,1,1,2]}
        compare_components([part],[part],{'part':'Imported'})
        with self.assertRaises(ValueError): compare_components([part],[part,part],{'part':'Imported'})
        with self.assertRaises(ValueError): compare_components([part],[dict(part,volume_mm3=3)],{'part':'Imported'})
        with self.assertRaises(ValueError): compare_components([part],[part],{'part':'Wrong'})
