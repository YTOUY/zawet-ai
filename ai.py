from contextlib import closing
from core import HOME,LOCK,load,save,run,NO_WINDOW
import requests,json,sqlite3,time,threading,subprocess,os,uuid,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import win32crypt

PROVIDERS={
'OpenAI':('https://api.openai.com/v1/chat/completions','gpt-4.1-mini'),
'Claude':('https://api.anthropic.com/v1/messages','claude-sonnet-4-6'),
'Gemini':('https://generativelanguage.googleapis.com/v1beta/openai/chat/completions','gemini-2.5-flash'),
'DeepSeek':('https://api.deepseek.com/chat/completions','deepseek-chat'),
'OpenRouter':('https://openrouter.ai/api/v1/chat/completions','openai/gpt-4.1-mini'),
'Ollama':('http://127.0.0.1:11434/v1/chat/completions','llama3.2')}
DB=HOME/'history.db'
with closing(sqlite3.connect(DB)) as db, db:
    db.execute('create table if not exists log(id integer primary key, at text, provider text, model text, question text, answer text, tin integer, tout integer, cost real)')
def secret(k):
    value=load('vault',{}).get(k)
    return win32crypt.CryptUnprotectData(bytes.fromhex(value),None,None,None,0)[1].decode() if value else ''

def put(k,v):
    with LOCK:
        data=load('vault',{})
        if v:data[k]=win32crypt.CryptProtectData(v.encode(),'Zawet AI',None,None,None,0).hex()
        else:data.pop(k,None)
        save('vault',data)

def settings():
    cfg=load('models',{})
    return {p:dict(model=cfg.get(p,{}).get('model',m),ready=bool(secret(p)) or p=='Ollama',
                   input=cfg.get(p,{}).get('input',0),output=cfg.get(p,{}).get('output',0)) for p,(_,m) in PROVIDERS.items()}

def configure(provider,model,token='',forget=False,price_in=0,price_out=0):
    if provider not in PROVIDERS:raise ValueError('Неизвестный провайдер')
    cfg=load('models',{})
    cfg[provider]=dict(model=model.strip() or PROVIDERS[provider][1],input=max(0,float(price_in)),output=max(0,float(price_out)))
    save('models',cfg)
    if token.strip() or forget:put(provider,'' if forget else token.strip())
    return settings()

def ask(provider,messages):
    url,_=PROVIDERS[provider]
    cfg=settings()[provider]
    if not cfg['ready']:raise ValueError('Добавь API-ключ в настройках')
    model=cfg['model']
    headers={}
    body=dict(model=model,messages=messages)
    if provider=='Claude':
        headers={'x-api-key':secret(provider),'anthropic-version':'2023-06-01'}
        body['max_tokens']=4096
    elif provider!='Ollama':headers['Authorization']='Bearer '+secret(provider)
    r=requests.post(url,json=body,headers=headers,timeout=(8,150),allow_redirects=False)
    if r.status_code!=200:raise ValueError('HTTP '+str(r.status_code)+' · Проверь ключ, модель и лимиты')
    data=r.json()
    text=''.join(x.get('text','') for x in data['content']) if provider=='Claude' else data['choices'][0]['message']['content']
    if not text:raise ValueError('Нет текстового ответа')
    usage=data.get('usage') or {}
    tin=usage.get('prompt_tokens',usage.get('input_tokens',0)) or 0
    tout=usage.get('completion_tokens',usage.get('output_tokens',0)) or 0
    cost=(tin*cfg['input']+tout*cfg['output'])/1000000 if (cfg['input'] or cfg['output']) and (tin or tout) else None
    with closing(sqlite3.connect(DB)) as db, db:db.execute('insert into log values(null,?,?,?,?,?,?,?,?)',(time.strftime('%Y-%m-%d %H:%M'),provider,model,messages[-1]['content'],text,tin,tout,cost))
    return dict(provider=provider,model=model,text=text,tin=tin,tout=tout,cost=cost)

def compare(providers,text,history=None,fallback=False):
    if not providers or len(providers)>6 or not text.strip():raise ValueError('Выбери модель и введи запрос')
    messages=(history or [])[-12:]+[dict(role='user',content=text)]
    def one(name):
        try:return ask(name,messages)
        except Exception as e:return dict(provider=name,error=str(e)[:200] if type(e)==ValueError else 'Модель недоступна или вернула неподдерживаемый ответ')
    if fallback:
        out=[]
        for name in providers:
            out.append(one(name))
            if 'text' in out[-1]:break
        return out
    with ThreadPoolExecutor(6) as pool:return list(pool.map(one,providers))

def history(clear=False):
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory=sqlite3.Row
        if clear:db.execute('delete from log')
        return dict(log=[dict(x) for x in db.execute('select * from log order by id desc limit 100')],
                    totals=[dict(x) for x in db.execute('select provider,sum(tin+tout) tokens,sum(cost) cost,count(*) calls from log group by provider')])

def gateway(body):
    p,model=body.get('model','').partition('/')[::2]
    if p not in PROVIDERS or model!=settings()[p]['model'] or body.get('stream'):raise ValueError('Нужна модель из /v1/models и stream=false')
    m=body['messages']
    if not m or not all(isinstance(x.get('content'),str) and x.get('role') in ('user','assistant','system') for x in m):raise ValueError('Поддерживаются текстовые сообщения')
    a=ask(p,m)
    return dict(id='chatcmpl-'+uuid.uuid4().hex,object='chat.completion',created=int(time.time()),model=body['model'],
        choices=[dict(index=0,message=dict(role='assistant',content=a['text']),finish_reason='stop')],
        usage=dict(prompt_tokens=a['tin'],completion_tokens=a['tout'],total_tokens=a['tin']+a['tout']))

tg={'status':'Выключен','queue':[]}
stop=threading.Event()
def telegram(method,**data):
    r=requests.post('https://api.telegram.org/bot'+secret('Telegram')+'/'+method,json=data,timeout=(5,25))
    if not r.ok:raise ValueError('Telegram · HTTP '+str(r.status_code))
    return r.json()['result']

def listen():
    offset=None
    while not stop.is_set():
        try:
            updates=telegram('getUpdates',offset=offset,timeout=10,allowed_updates=['message'])
            if stop.is_set():break
            tg['status']='Подключён'
            for u in updates:
                offset=u['update_id']+1
                msg=u.get('message',{})
                if msg.get('chat',{}).get('type')!='private' or msg.get('from',{}).get('id')!=load('owner',0):continue
                text=msg.get('text','').strip()
                if text.startswith('/ask ') and len(tg['queue'])<20:
                    tg['queue'].append(dict(id=str(u['update_id']),text=text[5:]))
                elif text=='/stop':tg['queue'].clear()
        except Exception:
            tg['status']='Проверь токен и отсутствие другого polling'
            stop.wait(10)
    tg['status']='Выключен'

def bridge(action='status',token='',owner='',task='',folder='',provider='Codex'):
    if action=='connect':
        if tg['status']!='Выключен':raise ValueError('Сначала отключи бота и дождись завершения')
        if not owner.isdigit() or int(owner)<1 or ':' not in token:raise ValueError('Укажи Telegram ID и токен отдельного бота')
        put('Telegram',token.strip())
        try:bot=telegram('getMe')
        except Exception:raise ValueError('Проверь токен и соединение')
        if telegram('getWebhookInfo').get('url'):raise ValueError('У бота есть webhook. Используй отдельного бота.')
        save('owner',int(owner));stop.clear();tg['status']='Подключение @'+bot['username']
        threading.Thread(target=listen,daemon=True).start()
    if action=='disconnect':
        stop.set();tg['queue'].clear();put('Telegram','')
    if action in ('accept','reject'):
        with LOCK:
            entry=next((x for x in tg['queue'] if x['id']==task),None)
            if not entry:raise ValueError('Задача уже снята')
            tg['queue'].remove(entry)
        if action=='accept':
            if provider=='Codex':
                path=Path(folder)
                if not folder or not path.is_dir():raise ValueError('Укажи папку проекта')
                text=run(['codex','exec','--ephemeral','--sandbox','read-only','--skip-git-repo-check','-'],180,path,entry['text'])
            else:text=ask(provider,[dict(role='user',content=entry['text'])])['text']
            if not stop.is_set():telegram('sendMessage',chat_id=load('owner',0),text=text[:3800])
    return tg


