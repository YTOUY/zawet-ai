import tempfile,unittest,os,json,sys,subprocess,base64,shutil
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
storage=tempfile.TemporaryDirectory()
os.environ['ZAWET_HOME']=storage.name
import core,ai,workshop
from PIL import Image

class TestZawet(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def test_skill(self):
        core.SKILLS['Test']=self.root
        key='b'*32
        folder=core.HOME/'review'/key
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'SKILL.md').write_text('abc')
        core.save('review-'+key,dict(slug='example',repo='test/demo',ref='123',digest=core.fingerprint(folder)))
        core.change_skill('Test',key)
        target=self.root/'example'/'SKILL.md'
        self.assertEqual(target.read_text(),'abc')
        core.change_skill('Test',key)
        target.write_text('custom')
        with self.assertRaises(ValueError):core.change_skill('Test',key)
        with self.assertRaises(ValueError):core.change_skill('Test',slug='example',remove=True)
        target.write_text('abc')
        core.change_skill('Test',slug='example',remove=True)
        self.assertFalse(target.exists())
        self.assertFalse(core.valid('../foo','con.txt'))
        with self.assertRaises(ValueError):core.review_file(key,'../bad')
    def test_context(self):
        (self.root/'main.py').write_text('x=123\npassword=12345678')
        (self.root/'.env').write_text('abcde')
        (self.root/'main2.py').write_text('x=123\npassword=12345678')
        d=workshop.context(str(self.root))
        self.assertNotIn('12345678',d['text'])
        self.assertNotIn('abcde',d['text'])
        self.assertEqual(d['skipped'],1)
    def test_gateway(self):
        ai.configure('OpenAI','test','local-test-key',price_in=1,price_out=2)
        self.assertNotIn('local-test-key',(core.HOME/'vault.json').read_text())
        response=Mock(status_code=200)
        response.json.return_value=dict(usage={'prompt_tokens':20,'completion_tokens':10},choices=[{'message':{'content':'answer'}}])
        with patch.object(ai.requests,'post',return_value=response):
            r=ai.gateway(dict(model='OpenAI/test',messages=[dict(role='user',content='hi')]))
            self.assertEqual(r['usage']['total_tokens'],30)
            self.assertEqual(ai.history()['log'][0]['cost'],.00004)
            self.assertEqual(len(ai.compare(['OpenAI','Ollama'],'q')),2)
            self.assertEqual(ai.compare(['Claude','OpenAI'],'q',fallback=True)[1]['text'],'answer')
        ai.configure('OpenAI','test',forget=True)
        self.assertFalse(ai.secret('OpenAI'))
    def test_telegram(self):
        core.save('owner',123)
        def events(method,**kw):
            if kw.get('offset'):ai.stop.set();return []
            return [dict(update_id=n,message={'from':{'id':uid},'chat':{'type':'private'},'text':'/ask hi'}) for n,uid in enumerate([77,123])]
        ai.stop.clear()
        with patch.object(ai,'telegram',side_effect=events):ai.listen()
        self.assertEqual(ai.tg['queue'],[{'id':'1','text':'hi'}])
        ai.bridge('reject',task='1')
        self.assertFalse(ai.tg['queue'])
    def test_manifest(self):
        for name in ['index.html','secret.js','.env','test.py','app.css']:(self.root/name).touch()
        self.assertEqual({i['path'] for i in workshop.manifest(str(self.root))},{'index.html','app.css'})
    @unittest.skipUnless(shutil.which('ffmpeg'),'requires ffmpeg')
    def test_media(self):
        image='data:image/png;base64,'+base64.b64encode((ROOT/'docs/skills.png').read_bytes()).decode()
        self.assertIn('--swatch-1',workshop.design(image)['css'])
        path=workshop.video([image,image],'wide',1)['path']
        r=core.run(['ffprobe','-v','error','-show_entries','stream=width,height,duration','-of','json',path])
        stream=json.loads(r)['streams'][0]
        self.assertEqual((stream['width'],stream['height'],float(stream['duration'])),(1280,720,2.0))
if __name__=='__main__':unittest.main()

