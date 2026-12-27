'use strict';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const token=location.hash.slice(1)||sessionStorage.session;
sessionStorage.session=token;history.replaceState(null,'','/');
const section=$('section'),dlg=$('dialog');
const esc=x=>String(x??'').replace(/[<>"'&]/g,c=>'&#'+c.charCodeAt(0)+';');
const fmt=x=>Number(x).toLocaleString('ru-RU');
const external=(url,label)=>'<a target="_blank" rel="noreferrer" href="'+esc(url)+'">'+esc(label)+' ↗</a>';
const read=id=>$('#'+id).value.trim();
const btn=(id,label,cls='')=>'<button id="'+id+'" class="'+cls+'">'+label+'</button>';
const input=(id,label,placeholder='',type='text',value='')=>'<label>'+label+'<input autocomplete="off" type="'+type+'" id="'+id+'" placeholder="'+esc(placeholder)+'" value="'+esc(value)+'"></label>';
const select=(id,items)=>'<select id="'+id+'">'+items.map(x=>'<option>'+esc(x)+'</option>').join('')+'</select>';
const panel=(html,cls='panel')=>'<div class="'+cls+'">'+html+'</div>';
const actions=html=>panel(html,'actions');
const list=rows=>panel(rows.join('')||'<p class="item">Список пока пуст</p>','list');
const row=(title,desc,end='')=>'<div class="item"><div><h3>'+esc(title)+'</h3><small>'+esc(desc)+'</small></div>'+end+'</div>';
const pill=(v,b=false)=>'<span class="pill'+(b?' bad':'')+'">'+esc(v)+'</span>';
function toast(text){const el=$('#toast');el.textContent=text;clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.textContent='',6500)}
window.onunhandledrejection=e=>toast(e.reason.message);
async function rpc(op,args={}){
 const resp=await fetch('/rpc',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({op,args})});
 const data=await resp.json();if(!resp.ok)throw Error(data.error||'Перезапусти приложение');return data.value
}
function bind(id,fn){
 const b=$('#'+id);b.onclick=async()=>{
  b.disabled=true;const original=b.textContent;b.textContent='Подожди…';
  try{await fn()}catch(e){if(dlg.open)$('#warn').textContent=e.message;else toast(e.message)}
  finally{b.disabled=false;b.textContent=original}
 }
}
function modal(title,html){
 dlg.innerHTML='<div class="stack"><div class="row"><h2>'+esc(title)+'</h2>'+btn('dismiss','Закрыть')+'</div><p id="warn" class="danger"></p>'+html+'</div>';
 $('#dismiss').onclick=()=>dlg.close();dlg.showModal()
}
function saveFile(name,data){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'text/plain;charset=utf-8'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
const pages=[
 ['Навыки','M3 7l9-5 9 5-9 5z M3 12l9 5 9-5M3 17l9 5 9-5',skills],
 ['Установлено','M4 13v7h16v-7M12 3v12m-5-5 5 5 5-5',installed],
 ['MCP','M7 3v6m10-6v6M4 9h16v3a8 8 0 0 1-16 0zM12 20v2',mcp],
 ['Чат','M3 4h18v13H9l-6 4zM7 9h10M7 13h7',chat],
 ['История и расходы','M4 20V9M12 20V3M20 20v-6',logs],
 ['AI Radar','M12 2a10 10 0 1 0 10 10M12 7a5 5 0 1 0 5 5M12 12l8-8',radar],
 ['Контекст','M3 5h7l3 3h8v12H3z',context],
 ['Дизайн','M3 3h18v18H3zM3 10h18M10 10v11',design],
 ['Видео','M3 5h13v14H3zM16 10l5-3v10l-5-3',video],
 ['Публикация','M4 15v6h16v-6M12 16V3M7 8l5-5 5 5',deploy],
 ['Telegram','M2 10l20-8-6 20-6-7zM10 15L22 2',telegram],
 ['Модели и API','M9 5H5v14h4M15 5h4v14h-4M13 8l-2 8',settings],
 ['Система','M3 4h18v13H3zM8 21h8M12 17v4',system]
];
$('nav').innerHTML=pages.map(([name,d],i)=>([3,6,10].includes(i)?'<hr>':'')+'<button><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="'+d+'"/></svg>'+name+'</button>').join('');
let current=0,gen=0;
function title(h,desc){section.innerHTML='<div><h1>'+h+'</h1><p>'+desc+'</p></div><div class="stack" id="body"></div>';return $('#body')}
function go(i){
 current=i;gen++;localStorage.page=i;all('nav button').forEach((el,j)=>el.classList.toggle('active',i===j));
 $('#crumb').textContent='Zawet AI   /   '+pages[i][0];window.scrollTo(0,0);
 pages[i][2]().catch(e=>toast(e.message))
}
all('nav button').forEach((el,i)=>el.onclick=()=>go(i));
$('#close').onclick=async()=>{if(confirm('Завершить работу приложения и локального API?')){await rpc('exit');document.body.textContent='Zawet AI остановлен';window.close()}};
const agents=['Codex','Claude Code','Cursor'];
let lastSearch='';
async function skills(){
 const body=title('Каталог навыков','Найди навык, проверь его файлы и выбери, с каким агентом он будет работать.');
 body.innerHTML='<div class="kit"><h2>Unslop для интерфейсов</h2><p>Разбор типографики, отступов и цвета от Дамира Соколовского. Посмотри, какие инструкции получит агент.</p>'+actions(btn('featured','Открыть Unslop ↗'))+'</div>'+
 actions('<input type="search" id="q" placeholder="Поиск по skills.sh" aria-label="Поиск" value="'+esc(lastSearch)+'">'+btn('search','Найти','primary'))+
 actions(['frontend','remotion','playwright','mcp-builder','postgres','pdf'].map(x=>'<button data-q="'+x+'">'+x+'</button>').join(''))+
 actions('<b>Подборки</b>'+['Интерфейсы','Видео','Базы данных','Документы','Проверка сайта'].map((x,i)=>'<button data-pack="'+i+'">'+x+'</button>').join(''))+'<div class="stack" id="results"></div>';
 $('#featured').onclick=()=>inspect('heydamir/unslop','unslop');
 let seq=0;const res=$('#results');
 async function search(pack){
  const n=++seq;lastSearch=read('q');res.textContent='Ищу навыки…';
  const d=await rpc('skills',{q:lastSearch});if(seq!==n)return;
  if(typeof pack==='number')d.items=d.items.filter(x=>[/frontend|unslop|react-|mobile-app|swift/,/remotion/,/postgres/,/pdf|docx|canvas-design/,/playwright-cli|webapp-testing|agent-browser|playwright-best/][pack].test(x.skillId));
  res.innerHTML='<div class="row"><h2>'+ (d.local?'Подборка':'Результаты')+' · '+d.items.length+'</h2><small>'+(d.error?'Нет связи, поиск в локальном каталоге':d.local?'Снимок каталога skills.sh':'skills.sh')+'</small></div>'+
  list(d.items.map((x,i)=>row(x.skillId,x.source,'<small>'+fmt(x.installs)+' установок</small><button data-index="'+i+'">Посмотреть</button>')));
  res.querySelectorAll('button').forEach(b=>b.onclick=()=>{const x=d.items[+b.dataset.index];inspect(x.source,x.skillId)})
 }
 all('[data-pack]').forEach(b=>b.onclick=()=>{$('#q').value='';search(+b.dataset.pack)});
 bind('search',search);$('#q').onkeydown=e=>{if(e.key==='Enter')search()};all('[data-q]').forEach(b=>b.onclick=()=>{$('#q').value=b.dataset.q;search()});await search()
}
async function inspect(repo,slug,agent='Codex'){
 const id=crypto.randomUUID();dlg.dataset.id=id;
 modal(slug,external('https://github.com/'+repo,repo)+'<p>Загружаю репозиторий для проверки. Скрипты навыка не запускаются.</p>');
 try{
  const d=await rpc('preview',{repo,slug});if(dlg.dataset.id!==id||!dlg.open)return;
  modal(slug,actions(external('https://github.com/'+repo+'/tree/'+d.ref,repo)+pill(d.ref.slice(0,9)))+
  '<p>Проверь инструкции и скрипты. Агент сможет использовать их после установки.</p>'+select('files',d.files)+'<pre id="doc">'+esc(d.text)+'</pre>'+actions(select('agent',agents)+btn('install','Установить или обновить','primary')));
  $('#files').value='SKILL.md';$('#agent').value=agent;
  $('#files').onchange=async()=>$('#doc').textContent=await rpc('review_file',{key:d.key,path:read('files')});
  bind('install',async()=>{await rpc('change_skill',{agent:read('agent'),key:d.key});dlg.close();toast('Готово. Перезапусти агента.');go(1)})
 }catch(e){if(dlg.dataset.id===id)$('#warn').textContent=e.message}
}
async function installed(){
 const body=title('Установлено','Здесь только навыки, добавленные через Zawet AI. Для обновления сначала откроется новая версия.');
 const data=await rpc('installed');
 body.innerHTML=list(data.map((x,i)=>row(x.slug,x.agent+' · '+x.repo+' · '+x.ref.slice(0,9),btn('u'+i,'Проверить обновление')+btn('r'+i,'Удалить','danger'))))+actions(btn('find','В каталог'));
 if(!body.isConnected)return;
 $('#find').onclick=()=>go(0);
 data.forEach((x,i)=>{bind('u'+i,()=>inspect(x.repo,x.slug,x.agent));bind('r'+i,async()=>{if(confirm('Удалить '+x.slug+' из '+x.agent+'?')){await rpc('change_skill',{agent:x.agent,slug:x.slug,remove:true});go(1)}})})
}
async function mcp(){
 const body=title('MCP для Codex','Подключи удалённые источники документации или GitHub. Для некоторых серверов нужна отдельная авторизация.');
 const d=await rpc('mcp');if(!body.isConnected)return;
 body.innerHTML=(d.configured===null?'<p>Codex CLI недоступен. Проверь раздел «Система».</p>':'')+list(Object.entries(d.catalog).map(([k,v])=>row(k,v,btn('m'+k,d.configured?.includes(k)?'Отключить':'Подключить'))))+'<p>Текущая конфигурация</p>'+actions((d.configured||[]).map(x=>pill(x)).join(''));
 Object.keys(d.catalog).forEach(k=>bind('m'+k,async()=>{if(confirm('Изменить конфигурацию Codex для '+k+'?')){await rpc('mcp',{name:k,action:d.configured?.includes(k)?'remove':'add'});go(2)}}))
}
async function settings(){
 const body=title('Модели и API','Укажи собственные ключи. Они хранятся на этом компьютере с защитой Windows DPAPI. Стоимость считается по твоим тарифам за миллион токенов.');
 const cfg=await rpc('settings');if(!body.isConnected)return;
 body.innerHTML='<div class="grid">'+Object.entries(cfg).map(([p,c])=>panel('<div class="row"><h2>'+p+'</h2>'+pill(c.ready?'Настроено':'Нет ключа',!c.ready)+'</div>'+input('model'+p,'Модель','','text',c.model)+(p==='Ollama'?'<small>Локальный сервер · 127.0.0.1:11434</small>':input('token'+p,'API-ключ',c.ready?'Оставь пустым для сохранения':'Вставь ключ','password'))+panel(input('in'+p,'Вход, $','','number',c.input)+input('out'+p,'Выход, $','','number',c.output),'prices')+actions(btn('save'+p,'Сохранить','primary')+(p!=='Ollama'&&c.ready?btn('del'+p,'Забыть ключ'):'')))).join('')+'</div>'+panel('<h2>Локальный шлюз</h2><p>Для текстовых запросов без стриминга. Укажи адрес ниже как Base URL. Список моделей доступен через GET /models, чат через POST /chat/completions. Не передавай ключ другим людям.</p><code>'+location.origin+'/v1</code>'+actions(btn('copykey','Скопировать ключ')+btn('rotate','Заменить ключ')));
 for(const p of Object.keys(cfg)){
  const update=async forget=>{await rpc('configure',{provider:p,model:read('model'+p),token:$('#token'+p)?.value||'',forget,price_in:+read('in'+p),price_out:+read('out'+p)});toast('Настройки сохранены');go(11)};
  bind('save'+p,()=>update(false));if($('#del'+p))bind('del'+p,()=>update(true))
 }
 bind('copykey',async()=>{await navigator.clipboard.writeText(await rpc('api_key'));toast('Ключ скопирован')});
 bind('rotate',async()=>{if(confirm('Старый ключ перестанет работать. Заменить?')){await rpc('api_key',{rotate:true});toast('Ключ заменён')}})
}
let conversation=[];
async function chat(){
 const body=title('Чат с моделями','Выбранные провайдеры получат запрос и контекст текущего диалога. Ответы сохраняются локально.');
 const cfg=await rpc('settings');if(!body.isConnected)return;
 const available=Object.keys(cfg).filter(k=>cfg[k].ready);
 body.innerHTML=panel(actions(available.map((k,i)=>'<label class="inline"><input type="checkbox" value="'+k+'" '+(!i?'checked':'')+'>'+k+'</label>').join('')+btn('config','Настроить модели'))+
 '<textarea id="question" placeholder="Чем помочь?"></textarea>'+actions(select('mode',['Сравнить ответы','По очереди до первого ответа'])+btn('send','Отправить','primary')+btn('new','Новый чат'))+'<small>Ollama работает, если модель загружена на компьютере. Для продолжения используется первый успешный ответ.</small>')+'<div id="answers" class="stack"></div>';
 $('#config').onclick=()=>go(11);$('#new').onclick=()=>{conversation=[];go(3)};
 const target=$('#answers');
 target.innerHTML=conversation.map(m=>'<pre>'+esc(m.content)+'</pre>').join('');
 bind('send',async()=>{
  const text=read('question'),providers=all('input:checked').map(i=>i.value),turn=conversation;
  const data=await rpc('compare',{text,providers,history:turn,fallback:$('#mode').selectedIndex===1});
  target.insertAdjacentHTML('beforeend','<h3>'+esc(text)+'</h3>'+panel(data.map(x=>panel('<h3>'+esc(x.provider)+' · '+esc(x.model)+'</h3><pre>'+esc(x.text||x.error)+'</pre>'+(x.text?'<small>'+x.tin+' вход · '+x.tout+' выход</small>':''))).join(''),'grid'));
  const best=data.find(x=>x.text);
  if(best){turn.push({role:'user',content:text},{role:'assistant',content:best.text});if(target.isConnected)$('#question').value=''}
 })
}
async function logs(){
 const body=title('История и расходы','Последние 100 запросов. Итоги за всё время, суммы в долларах по указанным на момент запроса тарифам.');
 const data=await rpc('history');if(!body.isConnected)return;
 body.innerHTML=list(data.totals.map(x=>row(x.provider,x.calls+' запросов · '+fmt(x.tokens)+' токенов',pill(x.cost==null?'Без оценки':'$'+x.cost.toFixed(5)))))+actions(btn('clear','Очистить историю'))+data.log.map(x=>'<details class="panel"><summary>'+esc(x.at+' · '+x.model+' · '+x.question.slice(0,65))+'</summary><pre>'+esc(x.question+'\n\n'+x.answer)+'</pre></details>').join('');
 bind('clear',async()=>{if(confirm('Удалить всю историю?')){await rpc('history',{clear:true});conversation=[];go(4)}})
}
async function radar(){
 const body=title('AI Radar','Проекты из GitHub Trending за неделю. Отбор по упоминаниям ИИ, агентов, моделей и MCP в описании.');
 body.textContent='Загружаю GitHub Trending…';
 try{
  const d=await rpc('radar');if(!body.isConnected)return;
  body.innerHTML='<small>'+(d.cache?'Из кеша · ':'')+esc(d.updated)+'</small>'+list(d.items.map(x=>row(x.name,x.desc,pill('+'+fmt(x.stars)+' ★')+external('https://github.com/'+x.name,'GitHub'))))+actions(btn('refresh','Обновить')+btn('digest','Скопировать дайджест','primary'));
  $('#refresh').onclick=()=>go(5);
  bind('digest',async()=>{await navigator.clipboard.writeText(d.items.map(x=>x.name+' · +'+x.stars+' ★\n'+x.desc+'\nhttps://github.com/'+x.name).join('\n\n'));toast('Скопировано')})
 }catch(e){body.textContent=e.message}
}


function folder(){
 return actions('<input id="path" placeholder="Папка проекта" value="'+esc(localStorage.folder||'')+'">'+btn('choose','Выбрать папку'))
}
function wire(){
 bind('choose',async()=>{const p=await rpc('choose');if(p){$('#path').value=p;localStorage.folder=p}});
 $('#path').onchange=()=>localStorage.folder=read('path')
}
async function context(){
 const body=title('Контекст проекта','Собери фрагменты исходников в Markdown для нового диалога. Содержимое остаётся локальным. Проверь текст на секреты перед отправкой.');
 body.innerHTML=panel(folder()+input('goal','Задача','Что уже сделано и с чего продолжить?')+input('budget','Лимит символов для исходников','','number',24000)+actions(btn('build','Собрать','primary')))+'<div class="stack" id="output"></div>';
 wire();bind('build',async()=>{
  const d=await rpc('context',{path:read('path'),goal:read('goal'),budget:+read('budget')});if(!body.isConnected)return;
  $('#output').innerHTML=actions(pill('Файлов в тексте '+d.used+' из '+d.files)+pill(fmt(d.chars)+' знаков')+pill('Пропущено крупных и повторов · '+d.skipped))+list(d.largest.map(([n,s])=>row(n,fmt(s)+' байт')))+
  '<textarea id="md" rows="14"></textarea>'+actions(btn('save','Скачать CONTEXT.md','primary')+btn('copy','Копировать'));
  $('#md').value=d.text;$('#save').onclick=()=>saveFile('CONTEXT.md',read('md'));bind('copy',()=>navigator.clipboard.writeText(read('md')))
 })
}
function fileData(file){return new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsDataURL(file)})}
async function design(){
 const body=title('Цвета из макета','Выбери скриншот. Получишь палитру по площади цветов, контраст для текста и готовые переменные CSS.');
 body.innerHTML='<div class="split">'+panel('<input type="file" id="pic" accept="image/png,image/jpeg,image/webp"><img hidden class="preview" alt="Исходный макет">')+'<div class="stack" id="palette"></div></div>';
 $('#pic').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  const image=await fileData(f);
  $('.preview').hidden=false;$('.preview').src=image;
  const d=await rpc('design',{image});if(!body.isConnected)return;
  $('#palette').innerHTML=panel(d.colors.map(x=>'<div class="swatch" style="background:'+x.color+';color:'+x.fg+'">'+x.color+' · '+x.share+'%</div>').join(''),'prices')+actions(btn('designDoc','Скачать DESIGN.md','primary')+btn('css','Копировать CSS'))+'<pre>'+esc(d.brief)+'</pre>';
  $('#designDoc').onclick=()=>saveFile('DESIGN.md',d.brief);bind('css',()=>navigator.clipboard.writeText(d.css))
 }
}
async function video(){
 const body=title('Видео из скриншотов','Собери немой MP4 из 1–12 кадров с плавным приближением. Нужен FFmpeg с libx264. До 40 МБ исходных файлов.');
 body.innerHTML=panel('<input type="file" id="slides" accept="image/png,image/jpeg,image/webp" multiple><div class="stack" id="queue"></div>'+actions(select('layout',['16:9','9:16','1:1'])+select('seconds',['3 секунды','2 секунды','4 секунды','5 секунд','6 секунд']))+actions(btn('make','Собрать MP4','primary')+btn('out','Папка результатов'))+'<p id="output"></p>');
 let files=[];
 function draw(){
  $('#queue').innerHTML=list(files.map((f,i)=>row(f.name,fmt(f.size)+' байт',i?btn('up'+i,'Выше'):'')));
  files.forEach((f,i)=>{if(i)$('#up'+i).onclick=()=>{files.splice(i-1,0,files.splice(i,1)[0]);draw()}})
 }
 $('#slides').onchange=e=>{files=[...e.target.files];draw()};
 bind('out',()=>rpc('open_folder'));
 bind('make',async()=>{
  if(files.length>12||!files.length||files.reduce((s,f)=>s+f.size,0)>40000000)throw Error('Выбери 1–12 файлов до 40 МБ');
  const box=$('#output'),layout=['wide','tall','square'][$('#layout').selectedIndex],seconds=parseInt(read('seconds'));
  const d=await rpc('video',{images:await Promise.all(files.map(fileData)),layout,seconds});
  box.textContent='Готово · '+d.path
 })
}
async function deploy(){
 const body=title('Публикация по SFTP','Для статических сайтов. Укажи новую папку внутри существующего каталога на своём сервере. Хост должен быть в known_hosts. Приложение не перезаписывает существующие папки.');
 body.innerHTML=panel(folder()+actions(btn('scan','Проверить файлы','primary')))+'<div id="output" class="stack"></div>';
 wire();bind('scan',async()=>{
  const path=read('path'),d=await rpc('manifest',{path});if(!body.isConnected)return;
  $('#output').innerHTML='<div class="split">'+panel('<h2>'+d.length+' файлов</h2><pre>'+esc(d.map(x=>x.path+' · '+fmt(x.size)+' Б').join('\n'))+'</pre>')+panel(input('host','Сервер')+input('port','Порт','','number',22)+input('login','Пользователь')+input('dest','Новая папка','/var/www/example/v1')+input('key','Путь к SSH-ключу')+input('password','Пароль или фраза ключа','','password')+btn('publish','Загрузить','primary'))+'</div>';
  bind('publish',async()=>{
   if(!confirm('Передать статические файлы из '+path+' на '+read('host')+'?'))return;
   const args={path,host:read('host'),port:read('port'),login:read('login'),folder:read('dest'),key:read('key'),password:read('password')};$('#password').value='';
   const total=await rpc('deploy',args);toast('Загружено файлов · '+total)
  })
 })
}
async function telegram(){
 const body=title('Telegram','Отдельный бот принимает /ask и текст задачи только от указанного владельца. Отправка запроса требует подтверждения здесь. Ответ уйдёт владельцу в Telegram.');
 const d=await rpc('bridge'),cfg=await rpc('settings');if(!body.isConnected)return;
 const off=d.status==='Выключен';
 body.innerHTML=panel(actions(pill(d.status)+btn('refresh','Обновить'))+(off?input('botToken','Токен нового бота','Не используй уже работающего бота','password')+input('owner','Твой числовой Telegram ID')+btn('connect','Подключить','primary'):btn('disconnect','Отключить')))+
 panel('<h2>Очередь · '+d.queue.length+'</h2>'+select('provider',['Codex',...Object.keys(cfg).filter(k=>cfg[k].ready)])+folder()+'<small>Codex работает только на чтение в выбранной папке. Облачным моделям отправляется только текст задачи. Команда /stop очищает очередь.</small>'+list(d.queue.map((x,i)=>row('Запрос '+x.id,x.text,btn('ok'+i,'Разрешить')+btn('no'+i,'Отклонить')))));
 wire();$('#refresh').onclick=()=>go(10);
 if(off)bind('connect',async()=>{await rpc('bridge',{action:'connect',token:read('botToken'),owner:read('owner')});go(10)});
 else bind('disconnect',async()=>{await rpc('bridge',{action:'disconnect'});go(10)});
 d.queue.forEach((x,i)=>['ok','no'].forEach(k=>bind(k+i,async()=>{
  await rpc('bridge',{task:x.id,action:k==='ok'?'accept':'reject',provider:read('provider'),folder:read('path')});go(10)
 })))
}
async function system(){
 const body=title('Система','Проверка команд в PATH. Для каталога нужен Git, для видео — FFmpeg. Облачный чат работает с ключами из настроек.');
 body.textContent='Проверяю установленные программы…';
 const d=await rpc('doctor');body.innerHTML=list(Object.entries(d).map(([k,v])=>row(k,v,pill(v.startsWith('Не ')?'Проверить':'Найдено',v.startsWith('Не ')))))+actions(external('https://github.com/YTOUY/zawet-ai','Исходный код')+external('https://skills.sh','skills.sh')+btn('data','Папка с данными'));
 if(body.isConnected)bind('data',()=>rpc('open_folder'))
}
go(pages[Number(localStorage.page)]?Number(localStorage.page):0);

