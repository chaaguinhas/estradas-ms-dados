#!/usr/bin/env python3
"""Confere dados.json contra base.json e mostra a situação atual. Sai com erro se algo estiver errado."""
import json,datetime as d
b=json.load(open('base.json'));p=json.load(open('dados.json'));T=json.load(open('trechos.json'))
t=d.datetime.fromisoformat(p['conferido']);assert t.tzinfo and t<=d.datetime.now(d.timezone.utc)+d.timedelta(minutes=5),'hora no futuro ou sem fuso'
I={i['id']:dict(i) for i in b['itens']}
assert all(x in I or x in {i['id'] for i in p['itens']} for x in p['remover']),'remover tem id desconhecido'
for i in p['itens']:I[i['id']]={**I.get(i['id'],{}),**i}
for x in p['remover']:I.pop(x,None)
for i in I.values():
  assert i['ti'] in('total','parcial','atencao') and -24.2<i['la']<-17 and -58.3<i['lo']<-50.8 and i.get('r') and i.get('t') and i.get('c'),i['id']
  assert not i.get('s') or i['s'] in T,('trecho desconhecido',i['id'])
L=p.get('livres',b['livres']);assert all(x in T for x in L)
for k in('rotas','fatos','fontes'):assert k not in p or (isinstance(p[k],list) and p[k] and all(isinstance(x,list) and len(x)==len(b[k][0]) for x in p[k])),k
print('OK',p['conferido'],{k:sum(i['ti']==k for i in I.values()) for k in('total','parcial','atencao')})
for i in sorted(I.values(),key=lambda i:i['r']):print(i['id'],i['ti'],i['r'],i.get('km',''),'|',i['t'],'|',i.get('s',''),'| terra' if i.get('terra') else '')
