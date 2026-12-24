#!/usr/bin/env python3
"""Baixa a ficha técnica (país, uva, teor, descrição) que as lojas publicam para os códigos de barras de bebidas.json."""
import json, re, html
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from coletar import get
P=Path(__file__).parent; B=json.loads((P/'bebidas.json').read_text())
S={'Savegnago':'www.savegnago.com.br','Atacadão':'www.atacadao.com.br','Pague Menos':'www.superpaguemenos.com.br','Covabra':'www.covabra.com.br'}
limpa=lambda t: re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',str(t)))).strip()
def f(x):
    b,(loja,h),e=x; out=[]
    for z in ({e,e.zfill(13)} if len(e)<13 else {e}):
        d,_=get(f'https://{h}/api/catalog_system/pub/products/search?fq=alternateIds_Ean:{z}')
        for p in d or []:
            spec={k:limpa(' / '.join(map(str,p.get(k,[])))) for k in p.get('allSpecifications') or [] if not re.search('(?i)multiplica',k)}
            out.append(dict(id=b['id'],loja=loja,ean=e,nome=p['productName'],spec=spec,desc=limpa(p.get('description',''))[:900],link=p['link']))
    return out
with ThreadPoolExecutor(12) as ex: R=sum(ex.map(f,[(b,s,e) for b in B for s in S.items() for e in b['eans'][:2]]),[])
(P/'agentes'/'fichas-lojas.json').write_text(json.dumps(R,ensure_ascii=False,indent=0))
teor=re.compile(r'(\d{1,2}(?:[.,]\d{1,2})?)\s?%')
for b in B:
    r=[x for x in R if x['id']==b['id']]
    t=[(x['loja'][:2],m) for x in r for m in teor.findall(json.dumps(x['spec'],ensure_ascii=False)+' '+x['desc'])]
    print(b['id'],len(r),t[:7])
