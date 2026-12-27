from core import HOME,save,load,run
import re,os,time,hashlib,uuid,base64,io,tempfile,json,zipfile,stat
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
import paramiko

SOURCE={'.py','.js','.jsx','.ts','.tsx','.html','.css','.md','.rs','.cpp','.go','.java','.kt','.swift','.vue','.svelte','.cs','.dart','.toml'}
WEB={'.html','.css','.js','.mjs','.png','.jpeg','.jpg','.webp','.avif','.svg','.ico','.woff','.woff2','.gif','.webmanifest'}
SKIP={'node_modules','build','dist','target','vendor','venv','__pycache__','coverage'}
def files(path,web=False):
    base=Path(path).resolve()
    if not path or not base.is_dir() or base==base.parent:raise ValueError('Укажи папку проекта')
    for root,dirs,names in os.walk(base):
        dirs[:]=sorted(d for d in dirs if not d.startswith('.') and (web or d not in SKIP) and (Path(root)/d).resolve().is_relative_to(base))
        for name in sorted(names):
            p=Path(root)/name
            if name.startswith('.') or p.suffix.lower() not in (WEB if web else SOURCE):continue
            if re.search('password|secret|credential|token|keyfile|private.key',name,re.I):continue
            if p.is_symlink() or not p.resolve().is_relative_to(base):continue
            yield p,p.relative_to(base).as_posix()

def context(path,goal='',budget=24000):
    budget=max(2000,min(int(budget),100000))
    chunks=[];size=0;total=0;seen=set();skipped=0;ranking=[]
    for p,name in files(path):
        if len(ranking)>=1500:break
        n=p.stat().st_size
        ranking.append([name,n])
        if n>300000:skipped+=1;continue
        txt=p.read_text('utf8',errors='replace')
        digest=hashlib.sha256(txt.encode()).digest()
        if digest in seen:skipped+=1;continue
        seen.add(digest);total+=len(txt)
        if size>=budget:continue
        txt=re.sub(r'(?im)^.*(?:api[_-]?key|password|secret|bearer\s|private key|sk-[\w-]{15,}|gh[pousr]_\w{20,}|bot[_-]?token).*$', '[скрыто]',txt)
        chunk=('\n### '+name+'\n\n'+txt)[:budget-size]
        chunks.append(chunk);size+=len(chunk)
    text='# '+Path(path).name+'\n\n'+goal+'\n\n'+'\n'.join(chunks)
    return dict(text=text,files=len(ranking),used=len(chunks),skipped=skipped,total=total,chars=len(text),largest=sorted(ranking,key=lambda x:-x[1])[:8])

def picture(image):
    if not image.startswith('data:image/'):raise ValueError('Нужно изображение')
    im=Image.open(io.BytesIO(base64.b64decode(image.split(',',1)[1])))
    if im.width*im.height>30000000:raise ValueError('Изображение больше 30 Мп')
    return ImageOps.exif_transpose(im).convert('RGB')

def design(image):
    im=picture(image)
    w,h=im.size
    im.thumbnail((360,360))
    pal=im.quantize(colors=8)
    rgb=pal.getpalette()
    colors=[]
    for n,i in sorted(pal.getcolors(),reverse=True):
        c=rgb[i*3:i*3+3]
        channels=[v/255 for v in c]
        lum=sum(k*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x,k in zip(channels,[.2126,.7152,.0722]))
        fg='#000000' if lum>.179 else '#ffffff'
        colors.append(dict(color='#%02x%02x%02x'%tuple(c),share=round(n*100/(pal.width*pal.height),1),fg=fg,contrast=round(max((lum+.05)/.05,1.05/(lum+.05)),2)))
    css=':root {\n'+''.join('  --swatch-%d: %s;\n  --on-swatch-%d: %s;\n'%(i,x['color'],i,x['fg']) for i,x in enumerate(colors,1))+'}'
    brief=f'# Цветовая схема · {w} × {h}\n\nГлавный цвет по площади — '+colors[0]['color']+'. Проверь, что он подходит для фона. Сохрани читаемость основного текста и видимость клавиатурного фокуса.\n\n'
    brief+='\n'.join(f"- {x['color']} · {x['share']}% изображения · текст {x['fg']} · контраст {x['contrast']}:1" for x in colors)
    return dict(colors=colors,css=css,brief=brief+'\n\n'+'~'*3+'css\n'+css+'\n'+'~'*3)

def video(images,layout='wide',seconds=3):
    if not 1<=len(images)<=12:raise ValueError('Выбери от 1 до 12 изображений')
    w,h={'wide':(1280,720),'tall':(720,1280),'square':(960,960)}[layout]
    frames=max(24,min(144,int(seconds)*24))
    with tempfile.TemporaryDirectory() as d:
        for i,image in enumerate(images):
            im=picture(image)
            im.thumbnail((w*2-96,h*2-96))
            canvas=Image.new('RGB',(w*2,h*2),'#101318')
            canvas.paste(im,((w*2-im.width)//2,(h*2-im.height)//2))
            canvas.save(Path(d)/f'{i:03}.png')
        target=HOME/('video-'+uuid.uuid4().hex[:8]+'.mp4')
        vf=f"zoompan=z='1+0.045*mod(on,{frames})/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={w}x{h}:fps=24,format=yuv420p"
        run(['ffmpeg','-loglevel','error','-i','%03d.png','-vf',vf,'-c:v','libx264','-preset','veryfast','-movflags','+faststart',str(target)],180,d)
        return dict(path=str(target),bytes=target.stat().st_size)

def manifest(path):
    out=[]
    for p,name in files(path,True):
        if not re.fullmatch(r'[\w./ @()+-]+',name):raise ValueError('Проверь имя файла '+name)
        out.append(dict(path=name,size=p.stat().st_size))
    if not any(x['path']=='index.html' for x in out):raise ValueError('В папке нужен index.html')
    if len(out)>2000 or sum(x['size'] for x in out)>150000000:raise ValueError('Максимум 2000 файлов и 150 МБ')
    return out

def deploy(path,host,login,folder,port=22,password='',key=''):
    entries=manifest(path)
    if not re.fullmatch(r'/[\w/-]+',folder) or folder.strip('/')=='':raise ValueError('Укажи отдельный абсолютный путь к новой папке')
    if not re.fullmatch(r'[\w.-]+',host):raise ValueError('Укажи хост без протокола')
    with paramiko.SSHClient() as c:
        c.load_system_host_keys()
        c.connect(host,port=int(port),username=login,password=password or None,key_filename=key or None,timeout=12,allow_agent=False,look_for_keys=False)
        with c.open_sftp() as s:
            s.mkdir(folder)
            made=set()
            for item in entries:
                rel=item['path'];p=Path(path)/rel
                if not p.resolve().is_relative_to(Path(path).resolve()):raise ValueError('Путь изменён')
                prefix=folder
                for part in rel.split('/')[:-1]:
                    prefix+='/'+part
                    if prefix not in made:s.mkdir(prefix);made.add(prefix)
                s.put(str(p),folder+'/'+rel)
    return len(entries)

