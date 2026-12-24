"""Cruza duas leituras independentes dos encartes. Uso: python3 cruzar.py leitura1.csv leitura2.csv"""
import csv,re,sys,unicodedata
from collections import defaultdict
def n(s): s=unicodedata.normalize('NFD',s.lower()); return set(re.findall(r'[a-z0-9]{3,}',''.join(c for c in s if not unicodedata.combining(c))))-{'vinho','whisky','chileno','argentino','tipos','750ml','700ml','660ml','nacional','espumante','brasileiro','portugues','aperitivo'}
def le(f): return list(csv.DictReader(open(f,encoding='utf-8-sig'),delimiter=';'))
A,B=le(sys.argv[1]),le(sys.argv[2]); k=lambda l:(l['arquivo'].split('/')[-1],round(float(l['preco'].replace(',','.')),2))
b=defaultdict(list)
for l in B: b[k(l)].append(l)
ok=0; so=[]
for l in A:
    m=next((x for x in b[k(l)] if n(x['produto'])&n(l['produto'])),None)
    if m: ok+=1; b[k(l)].remove(m); dif=[c for c in ('ml','valido_ate') if m[c]!=l[c]]; (dif or bool(m['condicao'])!=bool(l['condicao'])) and print('DIFERE',l['loja'],l['produto'][:45],l['preco'],[(l[c],m[c]) for c in dif],repr(l['condicao'][:25]),repr(m['condicao'][:25]))
    else: so.append(l)
print(ok,'iguais nas duas leituras')
for l in so: print('SÓ 1ª',l['arquivo'][-32:],l['loja'],l['produto'][:50],l['ml'],l['preco'],l['condicao'][:20],l['valido_ate'])
for v in b.values():
    for l in v: print('SÓ 2ª',l['arquivo'][-32:],l['loja'],l['produto'][:50],l['ml'],l['preco'],l['condicao'][:20],l['valido_ate'])
