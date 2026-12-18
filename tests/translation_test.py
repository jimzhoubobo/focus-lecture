"""Run from focus with .venv/bin/python tests/translation_test.py."""
import os, sys, unittest, json, io, runpy
from pathlib import Path
from unittest.mock import patch, Mock
engine=Path(__file__).resolve().parents[1]/'engine'
sys.path.insert(0,str(engine))
with_path=Path.cwd()
try:
    os.chdir(engine)
    import dub
finally:
    os.chdir(with_path)

class TranslationTest(unittest.TestCase):
    def test_language(self):
        for bad in (None,'','contemplating this problem, and leaving yourself open',
                    '大家好，Grant here。','那 essentially 是 pi 的定义','I am'):
            self.assertTrue(dub.untranslated(bad),bad)
        for good in ('导数和积分','x + y = 2','sin(x)','AI 技术','让 x 趋近于 0','π'):
            self.assertFalse(dub.untranslated(good),good)

    def test_retry_protocol(self):
        mlx=Mock()
        mlx.load.return_value=(Mock(),Mock())
        mlx.generate.side_effect=['Hello everyone','大家好','Hello again','Hello again',
                                  'One part, another part','One part, another part','一部分','另一部分']
        requests=io.StringIO('["Hello everyone","Hello again","One part, another part"]\n')
        output=io.StringIO()
        with patch.dict(sys.modules,mlx_lm=mlx), patch.object(sys,'stdin',requests), patch.object(sys,'stdout',output), patch.dict(os.environ):
            runpy.run_path(str(engine/'translate.py'))
        self.assertEqual(json.loads(output.getvalue()),['大家好',None,'一部分，另一部分。'])

    def test_mixed_track(self):
        cues=[dict(original=x,text=x) for x in ('直线','The slope')]
        with patch.object(dub.translator,'call',return_value='["斜率"]') as call:
            dub.translate(dict(lang='zh',cues=cues))
            call.assert_called_once_with(['The slope'])
        self.assertEqual([c['text'] for c in cues],['直线','斜率'])

    def test_reject_before_speech(self):
        plan=dict(lang='asr',cues=[dict(original='Hello everyone',text='Hello everyone')])
        with patch.object(dub.voice,'call') as voice:
            for lines in ([],[None],['Hello everyone']):
                with patch.object(dub.translator,'call',return_value=json.dumps(lines)):
                    with self.assertRaises(ValueError):dub.translate(plan)
            with self.assertRaises(ValueError):dub.render(plan,None)
            voice.assert_not_called()

if __name__=='__main__':unittest.main()
