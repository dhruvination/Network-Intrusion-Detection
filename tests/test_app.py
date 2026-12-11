import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main
from app.config import FEATURES,ROOT

class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patcher=patch.object(main,'DB',Path(self.tmp.name)/'history.db'); self.patcher.start()
        self.client=TestClient(main.app)
        self.values={key:example for key,(_,example) in FEATURES.items()}
    def tearDown(self):
        self.client.close(); self.patcher.stop(); self.tmp.cleanup()
    def test_pages(self):
        for path in ['/','/predict','/batch','/model','/history','/docs','/sample.csv','/static/style.css']:
            self.assertEqual(self.client.get(path).status_code,200,path)
    def test_manual(self):
        r=self.client.post('/predict',data=self.values); self.assertEqual(r.status_code,200); self.assertIn('Analysis results',r.text)
        self.assertIn('Manual',self.client.get('/history').text)
    def test_batch(self):
        r=self.client.post('/batch',files={'file':('sample.csv',(ROOT/'data/sample_traffic.csv').read_bytes(),'text/csv')}); self.assertEqual(r.status_code,200); self.assertIn('Showing 40 of 40',r.text); self.assertIn('data:text/csv;base64,',r.text)
    def test_invalid(self):
        r=self.client.post('/batch',files={'file':('bad.csv',b'x,y\n1,2','text/csv')}); self.assertIn('Missing columns',r.text)
        values=self.values.copy(); values['Flow Duration']=-1
        self.assertEqual(self.client.post('/api/predict',json=values).status_code,422)
    def test_api(self):
        r=self.client.post('/api/predict',json=self.values); self.assertEqual(r.status_code,200); self.assertIn('confidence',r.json()['prediction'])
        self.assertTrue(self.client.get('/api/health').json()['model_ready'])

if __name__=='__main__': unittest.main()
