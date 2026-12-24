#!/usr/bin/env python3
"""Baixa o preço de toda cerveja nos sites de Savegnago, Atacadão, Pague Menos, Covabra e Tenda.
Uso: python3 coletar.py   (grava precos-sites.csv nesta pasta; não faz login nem compra)"""
import csv, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

H = {'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json', 'Accept': 'application/json'}
CAMPINAS, CARAGUA = '13010-000', '11669-330'
# (site, CEP, quais vendedores; None = todos os que o site associa ao CEP)
VTEX = [('Savegnago', 'https://www.savegnago.com.br', CAMPINAS, {'savegnagoiocampinas43': 'Campinas loja 43'}),
        ('Atacadão', 'https://www.atacadao.com.br', CAMPINAS, None),
        ('Atacadão', 'https://www.atacadao.com.br', CARAGUA, None),
        ('Pague Menos', 'https://www.superpaguemenos.com.br', CAMPINAS, None),
        ('Covabra', 'https://www.covabra.com.br', CAMPINAS, None)]
COLUNAS = ['loja', 'unidade', 'produto', 'embalagem', 'ml', 'unidades_no_pack', 'preco_do_pack',
           'preco_por_unidade', 'preco_por_litro', 'sem_alcool', 'validade', 'origem', 'coletado_em', 'link']
AGORA = time.strftime('%Y-%m-%d %H:%M')
erros = []

def get(u, d=None):
    for n in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, data=d, headers=H), timeout=20)
            return json.load(r), r.headers.get('resources')
        except Exception as e:
            if n == 2: erros.append(f'{u[:110]} -> {e}')
            else: time.sleep(1)
    return None, None

def linha(loja, unidade, nome, preco, link, origem='site', validade=''):
    n = nome.lower()
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(ml|litros?|lt|l)\b', n)
    ml = round(float(m[1].replace(',', '.')) * (1 if m[2] == 'ml' else 1000)) if m else None
    p = (re.search(r'(\d+)\s*(?:unidades|unids?|und?s?|latas|garrafas)\b', n) or re.search(r'\b(\d+)\s*x\s*\d{3}', n) or re.search(r'\bcom (\d+) \d{3} ?ml', n)
         or re.search(r'(?:pack|fardo|caixa|kit|c/|com)\s*(?:c/|com)?\s*(\d+)\b(?!\s*(?:ml|l\b|,|\.|%))', n))
    un = int(p[1]) if p and 1 < int(p[1]) <= 48 else 1
    emb = next((e for r, e in [('barril', 'barril'), ('long ?neck|\\bln\\b', 'long neck'), ('lata|sleek|latão|\\blt\\b', 'lata'),
                               ('garrafa|gfa|vidro|retorn', 'garrafa')] if re.search(r, n)), '')
    return dict(zip(COLUNAS, [loja, unidade, nome.strip(), emb, ml or '', un, f'{preco:.2f}', f'{preco/un:.2f}',
        f'{preco/un/ml*1000:.2f}' if ml else '', 'sim' if re.search(r'zero|sem [aá]lcool|0[.,]0', n) else '', validade, origem, AGORA, link]))

def cerveja(nome, cats):
    return re.search('(?i)cerveja|chopp?\\b', nome + ' '.join(cats)) and not re.search('(?i)copo|taça|caneca|abridor|cooler|tulipa|cervejeira|porta', nome)

def catalogo(base):
    u = base + '/api/catalog_system/pub/products/search/cerveja?_from={}&_to={}'
    d, res = get(u.format(0, 49))
    total = int(res.split('/')[1]) if res else 0
    with ThreadPoolExecutor(4) as ex:
        resto = list(ex.map(lambda i: get(u.format(i, i + 49))[0] or [], range(50, total, 50)))
    itens = {}
    for p in sum(resto, d or []):
        if cerveja(p['productName'], p.get('categories', [])[:1]):
            for i in p['items']: itens[i['itemId']] = (i.get('nameComplete') or p['productName'], p['link'])
    return itens

def vtex(loja, base, cep, vendedores, itens):
    if not vendedores:
        reg, _ = get(f'{base}/api/checkout/pub/regions?country=BRA&postalCode={cep}')
        vendedores = {s['id']: s.get('name') or s['id'] for r in reg or [] for s in r['sellers'] if s['id'] != '1'}
    ids = list(itens)
    lotes = [(v, ids[i:i + 40]) for v in vendedores for i in range(0, len(ids), 40)]
    def cota(l):
        corpo = {'items': [{'id': i, 'quantity': 12, 'seller': l[0]} for i in l[1]], 'country': 'BRA', 'postalCode': cep}
        r, _ = get(base + '/api/checkout/pub/orderForms/simulation', json.dumps(corpo).encode())
        return [linha(loja, vendedores[l[0]], itens[i['id']][0], i['sellingPrice'] / 100, itens[i['id']][1])
                for i in (r or {}).get('items', []) if i.get('availability') == 'available' and i.get('sellingPrice') and i['id'] in itens]
    with ThreadPoolExecutor(4) as ex: return sum(ex.map(cota, lotes), [])

def tenda():
    u = 'https://api.tendaatacado.com.br/api/public/store/search?query=cerveja&page={}'
    d, _ = get(u.format(1))
    if not d: return []
    with ThreadPoolExecutor(3) as ex: pags = [d] + [p for p, _ in ex.map(lambda n: get(u.format(n)), range(2, d['total_pages'] + 1)) if p]
    return [linha('Tenda', 'site, sem loja confirmada', p['name'], p['price'], p['url'])
            for g in pags for p in g['products'] if p.get('price') and p.get('availability') == 'in_stock' and cerveja(p['name'], [])]

if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        cat = {b: ex.submit(catalogo, b) for b in {v[1] for v in VTEX}}
        t = ex.submit(tenda)
        cat = {b: f.result() for b, f in cat.items()}
        linhas = t.result() + sum((f.result() for f in [ex.submit(vtex, *v, cat[v[1]]) for v in VTEX]), [])
    unicas = {(l['loja'], l['unidade'], l['link'], l['produto'], l['preco_do_pack']): l for l in linhas}
    linhas = sorted(unicas.values(), key=lambda l: float(l['preco_por_litro'] or 9e9))
    if not linhas: sys.exit('Nada coletado:\n' + '\n'.join(erros))
    destino = Path(__file__).with_name('precos-sites.csv')
    with open(destino, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, COLUNAS, delimiter=';'); w.writeheader(); w.writerows(linhas)
    print(len(linhas), 'preços em', destino)
    for e in erros: print('ERRO', e)
