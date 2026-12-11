import json, os, urllib.request, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor
HTML = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI PERSONAL AGENT PRO</title><style>body{background:#101827;color:#e7eef8;font:16px system-ui;margin:auto;padding:20px;max-width:760px}section{background:#1c293c;padding:16px;border-radius:16px;margin:16px 0}textarea,button,select{box-sizing:border-box;width:100%;padding:12px;margin:8px 0;border-radius:9px;font:inherit}button{background:#50d6a0;color:#10251d;font-weight:bold;border:0}a{color:#8ccaff}small{color:#aabbd0}p{white-space:pre-wrap}</style><h1>AI PERSONAL AGENT PRO</h1><small>FREE · исследовательский помощник без ключей</small><section><label>Поручение<textarea id="q" rows="4" maxlength="300" placeholder="Например: экономика Беларуси"></textarea></label><select id="mode"><option value="research">Исследование открытых источников</option><option value="shopping">Поиск товаров</option><option value="plan">План выполнения задачи</option></select><button id="go">Выполнить</button><small>Без языковой модели: поиск и шаблонные планы, не автономный ИИ. Не вводите конфиденциальные данные.</small><div id="out"></div></section><section><h2>История на устройстве</h2><div id="history"></div><button id="clear">Очистить историю</button></section><script>
const $=x=>document.getElementById(x);let history=[];try{history=JSON.parse(localStorage.getItem('agentHistory')||'[]')}catch(e){}
function showHistory(){ $('history').replaceChildren();history.forEach(x=>{let b=document.createElement('button');b.textContent=x.q;b.onclick=()=>{$('q').value=x.q;$('mode').value=x.mode};$('history').append(b)})}showHistory();$('clear').onclick=()=>{history=[];localStorage.removeItem('agentHistory');showHistory()};
$('go').onclick=async()=>{let q=$('q').value.trim(),mode=$('mode').value;if(!q)return;$('go').disabled=true;$('out').textContent='Выполняется…';try{let r=await fetch('/api?'+new URLSearchParams({q,mode}));if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();$('out').replaceChildren();for(let x of d.items){let p=document.createElement('p');if(x.url){let a=document.createElement('a');a.href=x.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=x.title;p.append(a)}else p.textContent=x.title;let s=document.createElement('p');s.textContent=x.text||'';p.append(s);$('out').append(p)}history.unshift({q,mode});history=history.slice(0,30);localStorage.setItem('agentHistory',JSON.stringify(history));showHistory()}catch(e){$('out').textContent='Ошибка: '+e.message}finally{$('go').disabled=false}};
</script></html>"""
def wiki(q,lang):
 try:
  url='https://'+lang+'.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','list':'search','srsearch':q,'srlimit':4,'format':'json','utf8':1})
  req=urllib.request.Request(url,headers={'User-Agent':'PersonalResearchDashboard/1.0 (public research tool)'})
  with urllib.request.urlopen(req,timeout=7) as r: data=json.load(r)
  return [{'title':x['title'],'url':'https://'+lang+'.wikipedia.org/?curid='+str(x['pageid']),'text':'Энциклопедический источник; проверьте актуальность.'} for x in data['query']['search']]
 except Exception: return [{'title':'Wikipedia '+lang+': источник недоступен','text':'Попробуйте позже.'}]
def run(q,mode):
 enc=urllib.parse.quote_plus(q)
 if mode=='shopping':
  return [{'title':n,'url':u+enc,'text':'Откройте результаты и проверьте цену, наличие и доставку.'} for n,u in [('Kaspi','https://kaspi.kz/shop/search/?text='),('Onliner','https://catalog.onliner.by/search?query='),('eBay','https://www.ebay.com/sch/i.html?_nkw='),('Allegro','https://allegro.pl/listing?string='),('AliExpress','https://www.aliexpress.com/wholesale?SearchText=')]]
 if mode=='plan':
  return [{'title':str(i+1)+'. '+s,'text':q if i==0 else ''} for i,s in enumerate(['Уточнить цель и ограничения','Собрать первичные источники','Проверить факты и даты','Сопоставить результаты','Подготовить выводы и следующие действия'])]
 with ThreadPoolExecutor(max_workers=2) as pool:
  items=list(pool.map(lambda lang:wiki(q,lang),['ru','en']))
 return items[0]+items[1]+[{'title':'Дополнительный поиск','url':'https://www.google.com/search?q='+enc,'text':'Поиск первичных источников вручную.'}]
class Handler(BaseHTTPRequestHandler):
 def do_HEAD(self): self.respond(False)
 def do_GET(self): self.respond(True)
 def respond(self,body):
  p=urllib.parse.urlsplit(self.path)
  if p.path=='/health': data=b'{"status":"ok"}'; mime='application/json'
  elif p.path in ('/','/index.html'): data=HTML.encode();mime='text/html; charset=utf-8'
  elif p.path=='/favicon.ico': self.send_response(204);self.end_headers();return
  elif p.path=='/api':
   args=urllib.parse.parse_qs(p.query);q=args.get('q',[''])[0][:300];mode=args.get('mode',['research'])[0]
   data=json.dumps({'items':run(q,mode) if q and body else []},ensure_ascii=False).encode();mime='application/json; charset=utf-8'
  else: self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers()
  if body:self.wfile.write(data)
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
