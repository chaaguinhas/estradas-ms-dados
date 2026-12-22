#!/usr/bin/env python3
"""Recebe avisos do site e manda notificação pelo ntfy. Escuta só em 127.0.0.1."""
import base64,json,os,re,time,urllib.parse,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
TOPICO=os.environ['TOPICO'];BASE=os.environ.get('NTFY','https://ntfy.sh');LOG=os.environ.get('LOGAVISOS','/var/lib/estradas-avisos/avisos.log')
SIT={'Fechou','Abriu','Água na pista','Passa só carro leve','Outro'};ult=[]
limpa=lambda v,n:re.sub(r'[\x00-\x1f\x7f]+',' ',str(v or ''))[:n].strip()
class H(BaseHTTPRequestHandler):
  timeout=10
  def r(s,c,o):
    b=json.dumps(o).encode();s.send_response(c);s.send_header('Content-Type','application/json');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
  def do_GET(s):s.r(200,{'ok':True})
  def do_POST(s):
    try:
      n=int(s.headers.get('Content-Length',0));assert 0<n<900000
      d=json.loads(s.rfile.read(n));assert isinstance(d,dict)
      if d.get('site'):return s.r(200,{'ok':True})
      a,l,q,x=limpa(d.get('rodovia'),40),limpa(d.get('local'),120),d.get('situacao'),limpa(d.get('detalhe'),400);assert a and l and q in SIT
      z=str(d.get('foto') or '');foto=None
      if z:
        assert z.startswith('data:image/jpeg;base64,');foto=base64.b64decode(z.split(',',1)[1],validate=True);assert foto[:3]==b'\xff\xd8\xff'
    except Exception:return s.r(400,{'ok':False})
    g=time.time();ult[:]=[t for t in ult if g-t<3600]
    if len(ult)>=60:return s.r(429,{'ok':False})
    ult.append(g)
    nome=''
    if foto:
      P=os.path.dirname(LOG)
      for v in os.listdir(P):
        if v.endswith('.jpg') and g-os.path.getmtime(P+'/'+v)>7*86400:os.remove(P+'/'+v)
      nome=time.strftime('%Y%m%d-%H%M%S-')+os.urandom(2).hex()+'.jpg';open(P+'/'+nome,'wb').write(foto)
    with open(LOG,'a',encoding='utf-8') as f:f.write(json.dumps([time.strftime('%Y-%m-%d %H:%M'),a,l,q,x,nome],ensure_ascii=False)+'\n')
    m={'topic':TOPICO,'title':f'{q}: {a}','message':f'{l}\n{x}\n(relato, falta confirmar)','tags':['construction']}
    try:
      if foto:R=urllib.request.Request(BASE+'/'+TOPICO+'?'+urllib.parse.urlencode({'title':m['title'],'message':m['message'],'tags':'construction','filename':'aviso.jpg'}),foto,{'Content-Type':'image/jpeg'},method='PUT')
      else:R=urllib.request.Request(BASE,json.dumps(m).encode(),{'Content-Type':'application/json'})
      urllib.request.urlopen(R,timeout=15).read()
    except Exception as e:print('ntfy falhou',e,flush=True)
    s.r(200,{'ok':True})
  def log_message(s,*a):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('PORTA','8791'))),H).serve_forever()
