"""Run from focus with .venv-dub/bin/python tests/source_test.py."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from source import captions,url_for,plan,boundary

class SourceTest(unittest.TestCase):
    def test_url(self):
        self.assertIn('?p=2',url_for('b','BV1kX4y1u7GJ',2))
        for site,video in [('b','../x'),('y','https://foo'),('x','spUNpyF58BY')]:
            with self.assertRaises(ValueError):
                url_for(site,video,1)
    def test_srt(self):
        body='1\r\n00:00:03,360 --> 00:00:04,700\r\n第一行\r\n第二行\r\n'
        self.assertEqual(list(captions({'ext':'srt','data':body},None)),[(3.36,4.7,'第一行 第二行')])
    def test_json(self):
        body='{"events":[{"tStartMs":500,"dDurationMs":1400,"segs":[{"utf8":"Hi"}]}]}'
        self.assertEqual(list(captions({'ext':'json3','data':body},None)),[(.5,1.9,'Hi')])
    def test_partition(self):
        for duration in [2,17,18,19,21,22,35,37,80,101.875]:
            cues=[(t,min(duration,t+1),'讲解。') for t in range(0,int(duration),5)]
            src=dict(duration=duration,cues=cues,lang='zh')
            t=0
            seen=[]
            while t<duration:
                part=plan(src,None,t)
                self.assertEqual(t,part['start'])
                self.assertGreater(part['end'],t)
                seen.extend(c['at'] for c in part['cues'])
                t=part['end']
            self.assertEqual([x[0] for x in cues],seen)
if __name__=='__main__':unittest.main()
