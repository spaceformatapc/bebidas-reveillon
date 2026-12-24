#!/usr/bin/env python3
"""Baixa o preço de vinho, espumante e destilado em Campinas (Savegnago, Atacadão, Pague Menos e Covabra), com código de barras.
Uso: python3 coletar_bebidas.py   (grava precos-bebidas.csv nesta pasta; não faz login nem compra)"""
import csv, json, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from coletar import CAMPINAS, erros, get

# (rede, site, vendedores (None = os do CEP), categorias de bebida alcoólica no site)
SITES = [('Savegnago', 'https://www.savegnago.com.br', ['savegnagoiocampinas43'], ['12146/15288', '12146/15289', '12146/15290', '12146/15291']),
         ('Atacadão', 'https://www.atacadao.com.br', None, ['4/195', '4/202', '4/203', '4/230', '4/233']),
         ('Pague Menos', 'https://www.superpaguemenos.com.br', None, ['24/41', '24/119', '24/145']),
         ('Covabra', 'https://www.covabra.com.br', None, ['37/40', '37/43', '37/45'])]
COLUNAS = ['ean', 'loja', 'produto', 'ml', 'unidades_no_pack', 'preco', 'preco_cheio', 'lojas_com_esse_preco', 'categoria', 'coletado_em', 'link']

def itens(base, cat):
    u = f'{base}/api/catalog_system/pub/products/search/?fq=C:/{cat}/&_from={{}}&_to={{}}'
    d, res = get(u.format(0, 49)); total = int(res.split('/')[1]) if res else 0
    with ThreadPoolExecutor(3) as ex: resto = list(ex.map(lambda i: get(u.format(i, i + 49))[0] or [], range(50, min(total, 2500), 50)))
    return {i['itemId']: dict(ean=re.sub(r'\D', '', i.get('ean') or '').lstrip('0'), nome=(p['productName']).strip(), link=p['link'], cat=max(p['categories'], key=len))
            for p in sum(resto, d or []) for i in p['items']}

def rede(s):
    loja, base, vend, cats = s
    with ThreadPoolExecutor(3) as ex: I = {k: v for d in ex.map(lambda c: itens(base, c), cats) for k, v in d.items()}
    if not vend:
        r, _ = get(f'{base}/api/checkout/pub/regions?country=BRA&postalCode={CAMPINAS}')
        vend = [x['id'] for x in (r[0]['sellers'] if r else []) if x['id'] != '1']
        if loja == 'Atacadão': vend = [x['id'] for x in r[0]['sellers'] if 'campinas' in (x.get('name') or '').lower()] or vend
        vend = vend[:6]                              # poucas unidades bastam para saber o preço da rede
    ids, P, cheio = list(I), {}, {}
    def cota(l):
        v, lote = l
        r, _ = get(base + '/api/checkout/pub/orderForms/simulation', json.dumps({'items': [{'id': i, 'quantity': 1, 'seller': v} for i in lote], 'country': 'BRA', 'postalCode': CAMPINAS}).encode())
        return [(x['id'], x['sellingPrice'] / 100, (x.get('listPrice') or 0) / 100) for x in (r or {}).get('items', []) if x.get('availability') == 'available' and x.get('sellingPrice')]
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(cota, [(v, ids[i:i + 50]) for v in vend for i in range(0, len(ids), 50)]):
            for i, p, l in r: P.setdefault(i, []).append(p); cheio[i, p] = l
    out = []
    for i, ps in P.items():
        if i not in I: continue
        c = Counter(ps); p = min(c, key=lambda q: (-c[q], q)); n = I[i]['nome'].lower()   # preço da maioria das unidades
        m = re.search(r'(\d+(?:[.,]\d+)?)\s*(ml|litros?|lts?|l)\b', n)
        ml = round(float(m[1].replace(',', '.')) * (1 if m[2] == 'ml' else 1000)) if m else ''
        k = re.search(r'(?:pack|caixa|kit|c/|com)\s*(?:c/|com)?\s*(\d+)\s*(?:un|garrafas|x)', n)
        out.append(dict(zip(COLUNAS, [I[i]['ean'], loja, I[i]['nome'], ml, k[1] if k else 1, f'{p:.2f}', f'{cheio[i, p]:.2f}', c[p], I[i]['cat'], time.strftime('%Y-%m-%d %H:%M'), I[i]['link']])))
    print(f'{loja}: {len(I)} produtos no site, {len(out)} com preço em {len(vend)} unidade(s)')
    return out

if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: L = sum(ex.map(rede, SITES), [])
    if not L: sys.exit('Nada coletado:\n' + '\n'.join(erros))
    with open(Path(__file__).with_name('precos-bebidas.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, COLUNAS, delimiter=';'); w.writeheader(); w.writerows(sorted(L, key=lambda l: (l['ean'], float(l['preco']))))
    for e in erros[:10]: print('ERRO', e)
