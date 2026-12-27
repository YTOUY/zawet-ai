from pathlib import Path
import os,json,re,shutil,tempfile,subprocess,threading,hashlib,time,uuid,sqlite3
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT=Path(__file__).resolve().parent
HOME=Path(os.environ.get('ZAWET_HOME',Path(os.getenv('LOCALAPPDATA',Path.home()))/'ZawetAI'/'data'))
HOME.mkdir(exist_ok=True,parents=True)
LOCK=threading.RLock()
CAT=json.loads((ROOT/'catalog.json').read_text('utf-8-sig'))
SKILLS={'Codex':Path.home()/'.agents/skills','Claude Code':Path.home()/'.claude/skills','Cursor':Path.home()/'.cursor/skills'}
NO_WINDOW=getattr(subprocess,'CREATE_NO_WINDOW',0)
ENV={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'never','GIT_LFS_SKIP_SMUDGE':'1'}
def load(name,default):
    p=HOME/(name+'.json')
    with LOCK:return json.loads(p.read_text('utf8')) if p.exists() else default

def save(name,value):
    with LOCK:
        p=HOME/(name+'.json')
        t=p.with_suffix('.tmp')
        t.write_text(json.dumps(value,ensure_ascii=False,indent=2),'utf8')
        t.replace(p)

def run(args,timeout=25,cwd=None,stdin=None):
    r=subprocess.run(args,cwd=cwd,env=ENV,timeout=timeout,creationflags=NO_WINDOW,input=stdin,
                     capture_output=True,text=True,encoding='utf8',errors='replace')
    if r.returncode:raise ValueError((r.stderr or r.stdout or 'Команда не выполнена')[:380])
    return r.stdout.strip()

def get(url,**params):
    r=requests.get(url,params=params,timeout=(6,15),headers={'User-Agent':'ZawetAI/1.0'})
    if not r.ok:raise ValueError('Источник вернул HTTP '+str(r.status_code))
    return r.json()

def doctor():
    def version(x):
        if not shutil.which(x):return 'Не найден'
        try:return run([x,'-version' if x=='ffmpeg' else '--version'],8).splitlines()[0][:64]
        except Exception:return 'Не отвечает'
    names=['codex','claude','git','node','python','ffmpeg','ollama']
    with ThreadPoolExecutor(7) as pool:return dict(zip(names,pool.map(version,names)))

def skills(q=''):
    q=q.strip()[:80]
    if not q:return dict(items=sorted(CAT,key=lambda x:-x['installs']),local=True)
    try:
        items=get('https://skills.sh/api/search',q=q,limit=35)['skills']
        return dict(items=[{k:x[k] for k in ('source','skillId','installs')} for x in items if valid(x['source'],x['skillId'])],local=False)
    except Exception:return dict(items=[x for x in CAT if q.lower() in str(x).lower()],local=True,error=True)

def valid(repo,slug):
    return re.fullmatch(r'[\w-][\w.-]*/[\w-][\w.-]*',repo,re.ASCII) and re.fullmatch(r'[a-zA-Z0-9_][\w.-]{0,110}',slug,re.ASCII) and not slug.endswith('.')

def fingerprint(folder):
    h=hashlib.sha256()
    for f in sorted(folder.rglob('*')):
        if f.is_symlink() or getattr(f,'is_junction',lambda:False)():raise ValueError('Символические ссылки запрещены')
        if f.is_file():h.update(f.relative_to(folder).as_posix().encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()

def preview(repo,slug):
    if not valid(repo,slug):raise ValueError('Неверный источник')
    key=uuid.uuid4().hex
    cache=HOME/'review'/key
    cache.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        run(['git','-c','credential.interactive=false','-c','core.hooksPath=NUL','clone','-q','--depth=1','--no-checkout','https://github.com/'+repo+'.git',tmp],120)
        paths=run(['git','ls-tree','-r','--name-only','HEAD'],cwd=tmp).splitlines()
        choices=[p for p in paths if p.endswith('/'+slug+'/SKILL.md') or p==slug+'/SKILL.md']
        if not choices:choices=[p for p in paths if p=='SKILL.md' or p.endswith('/SKILL.md')]
        if len(choices)>1:
            choices=sorted([p for p in choices if p.endswith('/'+slug+'/SKILL.md') or p==slug+'/SKILL.md'],key=len)
        if not choices:raise ValueError('Не найден SKILL.md в основной ветке. Открой источник на skills.sh.')
        prefix=choices[0][:-len('SKILL.md')]
        entries=subprocess.check_output(['git','--literal-pathspecs','ls-tree','-rz','HEAD','--',prefix or '.'],cwd=tmp,creationflags=NO_WINDOW).split(b'\0')
        entries=[r for r in entries if r]
        if len(entries)>600:raise ValueError('Более 600 файлов. Проверь репозиторий вручную.')
        total=0
        with subprocess.Popen(['git','cat-file','--batch'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,creationflags=NO_WINDOW) as proc:
            try:
                for row in entries:
                    meta,filename=row.split(b'\t',1)
                    mode,kind,oid=meta.split()
                    parts=filename.decode()[len(prefix):].split('/')
                    if not mode.startswith(b'100') or any(p in ('','..','.') or ':' in p or '\\' in p or p.lower()=='.git' or Path(p).is_reserved() or p.endswith((' ','.')) for p in parts):raise ValueError('Неподдерживаемый тип файла')
                    target=cache.joinpath(*parts)
                    proc.stdin.write(oid+b'\n');proc.stdin.flush()
                    n=int(proc.stdout.readline().split()[-1]);total+=n
                    if total>25000000:raise ValueError('Размер навыка больше 25 МБ.')
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(proc.stdout.read(n));proc.stdout.read(1)
            finally:proc.stdin.close()
        ref=run(['git','rev-parse','HEAD'],cwd=tmp)
    text=(cache/'SKILL.md').read_text('utf8',errors='replace')
    if not prefix.endswith(slug+'/') and not re.search(r'(?m)^name:\s*["\']?'+re.escape(slug)+r'["\']?\s*$',text):raise ValueError('Имя навыка не совпадает с источником.')
    record=dict(repo=repo,slug=slug,ref=ref,digest=fingerprint(cache))
    save('review-'+key,record)
    return dict(**record,key=key,files=[p.relative_to(cache).as_posix() for p in cache.rglob('*') if p.is_file()],text=text[:60000])

def review_file(key,path):
    if not re.fullmatch('[a-f0-9]{32}',key):raise ValueError('Неверный идентификатор')
    base=(HOME/'review'/key).resolve()
    f=(base/path).resolve()
    if not f.is_relative_to(base) or not f.is_file():raise ValueError('Нет файла')
    return f.read_bytes()[:120000].decode('utf8','replace')

def change_skill(agent,key='',slug='',remove=False):
    with LOCK:
        installed=load('installed',{})
        if not remove:
            if not re.fullmatch('[a-f0-9]{32}',key):raise ValueError('Сначала проверь источник')
            info=load('review-'+key,None)
            if not info:raise ValueError('Предпросмотр устарел')
            slug=info['slug']
        if not valid('a/b',slug) or Path(slug).is_reserved():raise ValueError('Проверь имя навыка')
        base=SKILLS[agent];base.mkdir(parents=True,exist_ok=True)
        dst=base/slug
        identity=agent+'/'+slug
        old=installed.get(identity)
        if dst.is_symlink() or dst.resolve().parent!=base.resolve():raise ValueError('Недопустимый путь')
        if dst.exists() and (not old or fingerprint(dst)!=old['digest']):raise ValueError('Есть локальные изменения или чужая установка. Файлы сохранены.')
        if remove and not old:raise ValueError('Навык не управляется приложением')
        if not remove:
            src=HOME/'review'/key
            if fingerprint(src)!=info['digest']:raise ValueError('Повтори проверку файлов')
            if old and old['repo']!=info['repo']:raise ValueError('Другое происхождение навыка')
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            backup=Path(tmp)/'old'
            if not remove:shutil.copytree(src,Path(tmp)/'new')
            if dst.exists():dst.rename(backup)
            try:
                if remove:installed.pop(identity)
                else:
                    (Path(tmp)/'new').rename(dst)
                    installed[identity]=dict(**info,agent=agent)
                save('installed',installed)
            except Exception:
                if dst.exists():dst.rename(Path(tmp)/'failed')
                if backup.exists():backup.rename(dst)
                raise
        return list(installed.values())

MCP={'openai-docs':'https://developers.openai.com/mcp','context7':'https://mcp.context7.com/mcp','github':'https://api.githubcopilot.com/mcp/'}
def mcp(name='',action='list'):
    if action!='list':
        url=MCP[name]
        old=json.loads(run(['codex','mcp','list','--json']) or '[]')
        entry=next((x for x in old if x['name']==name),None)
        if action=='add' and not entry:run(['codex','mcp','add',name,'--url',url],45)
        elif action=='remove' and entry and entry.get('transport',{}).get('url')==url:run(['codex','mcp','remove',name])
        else:raise ValueError('Проверь существующую конфигурацию Codex')
    try:names=[x['name'] for x in json.loads(run(['codex','mcp','list','--json']) or '[]')]
    except Exception:names=None
    return dict(catalog=MCP,configured=names)



def radar():
    import html
    try:
        r=requests.get('https://github.com/trending?since=weekly',timeout=14)
        items=[]
        for card in r.text.split('<article')[1:]:
            title=re.search(r'<h2.*?href="/([\w.-]+/[\w.-]+)"',card,re.S)
            stars=re.search(r'([0-9,]+) stars this week',card)
            desc=re.search('<p .*?>(.*?)</p>',card,re.S)
            text=html.unescape(desc[1].strip()) if desc else ''
            if title and stars and re.search(r'\b(AI|LLMs?|agents?|Codex|Claude|MCP|models?|GPT|inference|skills?|agentic|diffusion)\b',text+' '+title[1],re.I):
                items.append(dict(name=title[1],desc=text[:350],stars=int(stars[1].replace(',',''))))
        if not items:raise ValueError()
        result=dict(updated=time.strftime('%d.%m.%Y %H:%M'),items=items)
        save('radar',result);return result
    except Exception:
        old=load('radar',None)
        if not old:raise ValueError('GitHub временно недоступен. Повтори позже.')
        return dict(**old,cache=True)

