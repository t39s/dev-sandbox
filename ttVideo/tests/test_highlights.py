import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
import zipfile
from test_ttvideo import report
import highlights as h


class HighlightsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.root=Path(cls.tmp.name)
        cls.archive=cls.root/'clips.zip'; cls.report=cls.root/'report.json';h.write(cls.report,report())
        with zipfile.ZipFile(cls.archive,'x') as z:
            for i in range(1,13):
                p=cls.root/f'2000_0101_g2_r{i:02}.mp4'
                # Distinct picture and tone, 12 clips, second game, different let.
                color=f'0x{(i*1163+0x104030):06x}'
                sp.run(['ffmpeg','-v','error','-nostdin','-f','lavfi','-i',f'color=c={color}:s=478x270:r=30',
                        '-f','lavfi','-i',f'sine=frequency={330+37*i}:sample_rate=48000','-t','1.2' if i==12 else '0.6',
                        '-c:v','libx264','-threads','2','-c:a','aac',str(p)],check=True)
                z.write(p,p.name)
        d=cls.root/'extract';d.mkdir()
        c,*_=h.catalog(cls.archive,cls.report,2,[3],18,'Synthetic fixture boundary',d)
        cls.catalog=cls.root/'catalog.json';h.write(cls.catalog,c)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_core_identity(self):h.verify_core()
    def test_alternate_game_and_order(self):
        d=h.decision(self.catalog,[12,3,1],True,'Synthetic nonchronological order','test')
        path=self.root/'decision.json';h.write(path,d)
        out=self.root/'render'; h.render(self.archive,self.report,self.catalog,path,out)
        e=h.load(out/'evidence.json'); spans=e['source_spans']
        self.assertEqual([(s['clip'],s['phase']) for s in spans],[(12,'rally'),(3,'rally'),(1,'rally'),(12,'final')])
        self.assertEqual(spans[1]['score']['games'],{'A':1,'B':0})
        self.assertTrue(spans[1]['score']['let']);self.assertEqual(spans[-1]['score']['games'],{'A':1,'B':1})
        self.assertEqual(e['frames'],72)
        with self.assertRaises(FileExistsError): h.render(self.archive,self.report,self.catalog,path,out)
    def test_selection_rejected(self):
        for sel in ([],[1,1],[13],[0],[True]):
            with self.subTest(sel=sel),self.assertRaises(ValueError):h.decision(self.catalog,sel,True,'test','test')
    def test_no_tail(self):
        c=h.load(self.catalog);c['final_interval']=None
        p=self.root/'no_tail.json';h.write(p,c)
        with self.assertRaises(ValueError):h.decision(p,[1],True,'test','test')
    def test_catalog_tampering(self):
        c=h.load(self.catalog);c['clips'][0]['score']['before']['A']=1
        p=self.root/'tampered.json';h.write(p,c)
        d=h.decision(p,[1],True,'test','test');dp=self.root/'tampered_decision.json';h.write(dp,d)
        with self.assertRaisesRegex(ValueError,'catalog/source mismatch'):h.render(self.archive,self.report,p,dp,self.root/'bad')
        self.assertFalse((self.root/'bad').exists())
    def test_decision_tampering(self):
        d=h.decision(self.catalog,[1],True,'test','test');d['score_overlay']='none';p=self.root/'bad_decision.json';h.write(p,d)
        with self.assertRaisesRegex(ValueError,'invalid decision'):h.render(self.archive,self.report,self.catalog,p,self.root/'bad2')
    def test_wrong_let_count(self):
        p=self.root/'extract2';p.mkdir()
        with self.assertRaises(ValueError):h.catalog(self.archive,self.report,2,[],None,'',p)
    def test_unsafe_zip_entry(self):
        p=self.root/'unsafe.zip'
        with zipfile.ZipFile(p,'x') as z:z.writestr('../evil.mp4',b'not video')
        d=self.root/'extract3';d.mkdir()
        with self.assertRaises(ValueError):h.extract(p,d)
        self.assertEqual(list(d.iterdir()),[])

if __name__=='__main__':unittest.main()
