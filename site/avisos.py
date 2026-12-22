#!/usr/bin/env python3
"""Recebe avisos do site e manda notificação pelo ntfy. Escuta só em 127.0.0.1."""
import json,os,re,time,urllib.request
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
      n=int(s.headers.get('Content-Length',0));assert 0<n<4000
      d=json.loads(s.rfile.read(n));assert isinstance(d,dict)
      if d.get('site'):return s.r(200,{'ok':True})
      a,l,q,x=limpa(d.get('rodovia'),40),limpa(d.get('local'),120),d.get('situacao'),limpa(d.get('detalhe'),400);assert a and l and q in SIT
    except Exception:return s.r(400,{'ok':False})
    g=time.time();ult[:]=[t for t in ult if g-t<3600]
    if len(ult)>=60:return s.r(429,{'ok':False})
    ult.append(g)
    with open(LOG,'a',encoding='utf-8') as f:f.write(json.dumps([time.strftime('%Y-%m-%d %H:%M'),a,l,q,x],ensure_ascii=False)+'\n')
    m={'topic':TOPICO,'title':f'{q}: {a}','message':f'{l}\n{x}\n(relato, falta confirmar)','tags':['construction']}
    try:urllib.request.urlopen(urllib.request.Request(BASE,json.dumps(m).encode(),{'Content-Type':'application/json'}),timeout=8).read()
    except Exception as e:print('ntfy falhou',e,flush=True)
    s.r(200,{'ok':True})
  def log_message(s,*a):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('PORTA','8791'))),H).serve_forever()
