import sys, unittest, tempfile, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ttvideo as t


def report():
    m=dict(date='2000-01-01',players={k:{'name':'Player '+k} for k in 'AB'},initialServer='A',bestOf=5,handicap={'enabled':False})
    rows=[]
    for g,win,first in [(1,'A','A'),(2,'B','B')]:
        score=dict(A=0,B=0)
        for n in range(1,12):
            server=first if ((n-1)//2)%2==0 else ('A' if first=='B' else 'B')
            score[win]+=1
            rows.append(dict(gameNumber=g,rallyNumber=n,winner=win,verification=dict(server=server,scoreAfter=score.copy())))
    return dict(format='ttscore-match',schemaVersion=1,match=m,rallies=rows)


class Test(unittest.TestCase):
    def test_game2_let(self):
        plan=t.score_plan(report(),2,12,[3]); self.assertEqual(plan[0]['games'],dict(A=1,B=0)); self.assertEqual(plan[0]['server'],'B'); self.assertEqual(plan[2]['before'],plan[3]['before']); self.assertEqual(plan[2]['server'],plan[3]['server']); self.assertEqual(plan[-1]['games'],dict(A=1,B=1)); self.assertIsNone(plan[-1]['server'])
    def test_bad_report(self):
        r=report(); r['rallies'][-1]['verification']['scoreAfter']['A']=1
        with self.assertRaises(ValueError): t.score_plan(r,2,12,[3])
    def test_lets(self):
        for lets in [[],[3,3],[0]]:
            with self.assertRaises(ValueError): t.score_plan(report(),2,12,lets)
    def test_bounds(self):
        m=dict(schema=1,prefix='2000_0101_g2',complete=True,rallies=[dict(number=1,start=0,end=2,observation='synthetic')],final_end=4)
        self.assertEqual(len(t.validate_manifest(m,4)),1)
        m['prefix']='../evil'
        with self.assertRaises(ValueError): t.validate_manifest(m,4)
    def test_synthetic_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'synthetic.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=478x270:rate=10','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','8','-c:v','libx264','-threads','2','-c:a','aac',str(source)],check=True)
            rows=[dict(number=n+1,start=n*4,end=n*4+3,observation='synthetic') for n in range(12)]
            m=dict(schema=1,prefix='2000_0101_g2',complete=True,rallies=rows,final_end=77,source_sha256=t.digest(source))
            cut=t.execute('cut',source,m,root/'cut'); self.assertEqual(len(cut['files']),12)
            result=t.execute('mount',source,m,root/'mount',report(),[3]); self.assertEqual(result['files'][0]['frames'],66)
            with self.assertRaises(FileExistsError): t.execute('cut',source,m,root/'cut')

if __name__=='__main__': unittest.main()
