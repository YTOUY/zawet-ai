from pathlib import Path
import tempfile,subprocess,sys,os,time,requests
from playwright.sync_api import sync_playwright
from PIL import Image
root=Path(__file__).resolve().parents[1]
os.chdir(root)
with tempfile.TemporaryDirectory() as d:
    pth=Path(d)/'url'
    cmd=['dist/ZawetAI.exe'] if '--exe' in sys.argv else ['.venv/Scripts/python','app.py']
    server=subprocess.Popen(cmd+['--test-port',str(pth)],env={**os.environ,'ZAWET_HOME':d},creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for i in range(240):
            if pth.exists() and pth.stat().st_size:break
            time.sleep(.25)
        url=pth.read_text()
        base,key=url.split('#')
        assert requests.post(base+'rpc').status_code==401
        auth={'Authorization':'Bearer '+key}
        def rpc(op,**args):
            res=requests.post(base+'rpc',headers=auth,json={'op':op,'args':args})
            assert res.ok,res.text
            return res.json()['value']
        assert requests.post(base+'rpc',headers={**auth,'Origin':'https://example.com'}).status_code==403
        api={'Authorization':'Bearer '+rpc('api_key')}
        assert requests.get(base+'v1/models',headers=api).json()['data'][0]['id'].startswith('Ollama/')
        assert requests.post(base+'rpc',headers=api).status_code==401
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel='chrome')
            p=b.new_page(viewport={'width':1360,'height':900})
            p.set_default_timeout(12000)
            errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
            p.goto(url);p.wait_for_selector('[data-index]')
            assert p.locator('[data-index]').count()>10
            p.screenshot(path='docs/skills.png')
            for i,selector in [(1,'#find'),(2,'#mcontext7'),(3,'#send'),(4,'#clear'),(6,'#build'),(7,'#pic'),(8,'#slides'),(9,'#scan'),(10,'#owner'),(11,'#saveOpenAI'),(12,'#data')]:
                p.locator('nav button').nth(i).click()
                p.wait_for_selector(selector)
                if i==6:
                    p.fill('#path',str(root/'ui'));p.click('#build');p.wait_for_selector('#md')
                    assert 'app.js' in p.input_value('#md') or 'style.css' in p.input_value('#md')
                if i==7:
                    p.set_input_files('#pic','docs/skills.png');p.wait_for_selector('#designDoc')
                    p.screenshot(path='docs/design.png')
                if i==9:
                    p.fill('#path',str(root/'ui'));p.click('#scan');p.wait_for_selector('#publish')
                if i==11:
                    p.fill('#tokenOpenAI','test-only');p.click('#saveOpenAI');p.wait_for_selector('#delOpenAI')
                    assert 'test-only' not in (Path(d)/'vault.json').read_text()
                if i==12:p.screenshot(path='docs/system.png')
                assert p.evaluate('document.body.scrollWidth <= innerWidth'),i
            p.locator('nav button').nth(5).click()
            p.wait_for_selector('#digest',timeout=30000)
            assert not errors,errors
            print('QA OK',cmd[0],flush=True)
            rpc('exit')
            server.wait(15)
            b.close()
    finally:
        if server.poll() is None:server.terminate()

