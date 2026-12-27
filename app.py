from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import os,json,secrets,sys,subprocess,threading,webbrowser,shutil,time,tempfile,traceback
from pathlib import Path
import core,ai,workshop

TOKEN=secrets.token_urlsafe(32)
operations={x.__name__:x for x in (core.doctor,core.skills,core.preview,core.change_skill,core.review_file,core.mcp,core.radar,
    ai.settings,ai.configure,ai.history,ai.compare,ai.bridge,workshop.context,workshop.design,workshop.video,workshop.manifest,workshop.deploy)}

def api_key(rotate=False):
    if rotate or not ai.secret('gateway'):ai.put('gateway',secrets.token_urlsafe(32))
    return ai.secret('gateway')

def choose():
    import tkinter as tk
    from tkinter import filedialog
    root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
    try:return filedialog.askdirectory(parent=root)
    finally:root.destroy()

def open_folder():
    os.startfile(str(core.HOME))

operations.update(api_key=api_key,installed=lambda:list(core.load('installed',{}).values()),choose=choose,open_folder=open_folder)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,obj,status=200,typ='application/json'):
        payload=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers();self.wfile.write(payload)
    def do_GET(self):self.handle_api(False)
    def do_POST(self):self.handle_api(True)
    def handle_api(self,post):
        host=f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host:return self.reply({},403)
        if not post and self.path in ('/','/style.css','/app.js','/mark.svg'):
            f=core.ROOT/'ui'/('index.html' if self.path=='/' else self.path[1:])
            return self.reply(f.read_bytes(),200,{'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml'}[f.suffix])
        public=self.path.startswith('/v1/')
        expected=ai.secret('gateway') if public else TOKEN
        if not expected or not secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+expected):return self.reply({'error':'Unauthorized'},401)
        try:
            n=int(self.headers.get('Content-Length',0))
            if n<0 or n>64000000:return self.reply({'error':'Лимит запроса 64 МБ'},413)
            d=json.loads(self.rfile.read(n)) if n else {}
            if self.path=='/v1/models' and not post:
                return self.reply(dict(object='list',data=[dict(id=k+'/'+v['model'],object='model') for k,v in ai.settings().items() if v['ready']]))
            if self.path=='/v1/chat/completions' and post:return self.reply(ai.gateway(d))
            if self.path!='/rpc' or not post:return self.reply({},404)
            if d['op']=='exit':
                self.reply(dict(value=True));threading.Thread(target=self.server.shutdown).start();return
            result=operations[d['op']](**d.get('args',{}))
            self.reply(dict(value=result))
        except Exception as e:
            msg='Ошибка соединения. Проверь доступ к сервису.' if isinstance(e,core.requests.RequestException) else str(e)[:320]
            if isinstance(e,FileNotFoundError):msg='Не найдена программа или файл. Проверь путь и раздел «Система».'
            self.reply(dict(error=msg),400)

def install():
    import tkinter as tk
    from tkinter import messagebox
    from win32com.client import Dispatch
    root=tk.Tk();root.withdraw()
    directory=core.HOME.parent/'bin'
    if not messagebox.askyesno('Zawet AI','Установить Zawet AI для текущего пользователя?\n\n'+str(directory)+'\n\nДобавить ярлык в меню «Пуск».'):return
    directory.mkdir(exist_ok=True,parents=True)
    target=directory/'ZawetAI.exe'
    shutil.copyfile(sys.executable,target)
    shortcut=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Zawet AI.lnk'
    link=Dispatch('WScript.Shell').CreateShortcut(str(shortcut))
    link.TargetPath=str(target);link.WorkingDirectory=str(directory);link.Save()
    subprocess.Popen([str(target)],env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'})

def main():
    if Path(sys.executable).stem.lower().endswith('setup') or '--install' in sys.argv:
        return install()
    if '--test-port' in sys.argv:
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    else:
        import win32event,win32api
        mutex=win32event.CreateMutex(None,False,'Local\\ZawetAI-v1')
        if win32api.GetLastError()==183:
            import win32gui,win32con
            win32gui.EnumWindows(lambda h,x:win32gui.ShowWindow(h,win32con.SW_RESTORE) if 'Zawet AI' in win32gui.GetWindowText(h) else None,None)
            return
        try:server=ThreadingHTTPServer(('127.0.0.1',17846),Handler)
        except OSError:server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    url=f'http://127.0.0.1:{server.server_port}/#'+TOKEN
    if '--test-port' in sys.argv:
        Path(sys.argv[sys.argv.index('--test-port')+1]).write_text(url,'utf8')
    else:
        browsers=[Path(os.getenv('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe',Path(os.getenv('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe']
        exe=next((x for x in browsers if x.is_file()),None)
        if exe:
            p=subprocess.Popen([str(exe),'--user-data-dir='+str(core.HOME/'window'),'--no-first-run','--no-default-browser-check','--app='+url])
            def watch():
                started=time.time();p.wait()
                if time.time()-started>3:server.shutdown()
            threading.Thread(target=watch,daemon=True).start()
        else:webbrowser.open(url)
    server.serve_forever()
    ai.stop.set();server.server_close()
if __name__=='__main__':
    try:main()
    except Exception:
        import tkinter.messagebox as box
        box.showerror('Zawet AI',traceback.format_exc()[-800:])

