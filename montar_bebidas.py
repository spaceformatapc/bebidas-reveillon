#!/usr/bin/env python3
"""Calcula o preço médio de cada vinho, espumante e destilado de bebidas.json e atualiza index.html.
Uso: python3 montar_bebidas.py AAAA-MM-DD [--conferido]

Lê precos-bebidas.csv (gerado por coletar_bebidas.py) e, se existir, lidos-bebidas-AAAA-MM-DD.csv (encartes), com as colunas
  loja;produto;ml;preco;condicao;valido_ate;link      (preco de UMA garrafa; condicao vazia = preço para todos)
Nos sites o produto é reconhecido pelo código de barras; nos encartes, pelo nome. Se algo parecer errado, para sem mexer na página."""
import json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from montar import le

P = Path(__file__).parent
RESTRITO = r'clube|\bapp\b|cart[aã]o|cadastro|cliente mais|s[oó]ci|a partir de'   # limite por CPF não atrapalha quem leva poucas garrafas
MINIMO = 3      # redes para a média entrar na página

def nome(p):     # minúsculas, sem acento e sem o "(exceto ...)" dos encartes
    p = unicodedata.normalize('NFD', re.sub(r'\(exceto[^)]*\)', '', p.lower()))
    return ' '.join(''.join(c for c in p if not unicodedata.combining(c)).split())

def precos(bebidas, sites, lidos, dia):
    avisos, R = [], defaultdict(dict)
    dono = {e: b for b in bebidas for e in b['eans']}
    v = defaultdict(list)
    for l in sites:
        if (b := dono.get(l['ean'])) and l['unidades_no_pack'] == '1': v[b['id'], l['loja']].append((float(l['preco']), l['link'], float(l.get('preco_cheio') or 0)))
    for (i, loja), ps in v.items():                  # várias uvas da mesma linha: vale o preço mais comum na rede
        n = Counter(p for p, _, _ in ps); p = min(n, key=lambda q: (-n[q], q)); k, cheio = next((k, c) for q, k, c in ps if q == p)
        R[i][loja] = dict(preco=p, link=k, fonte='site')
        if loja == 'Pague Menos' and cheio > p * 1.03: R[i][loja]['clube'] = 1   # promoção do site que na loja pode valer só para o clube
    e = defaultdict(list)
    for l in lidos:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', l['valido_ate']): avisos.append(f'valido_ate inválido: {l}'); continue
        if l['valido_ate'] < dia or re.search(RESTRITO, l['condicao'].lower()): continue
        for b in (b for b in bebidas if re.search(b['regex'], nome(l['produto']))):   # "Espumante Salton tipos" vale para mais de um
            if not l['ml']: avisos.append(f"sem volume, ficou de fora: {l['loja']} {l['produto']} {l['preco']}"); break
            if abs(int(l['ml']) / b['ml'] - 1) <= .03: e[b['id'], l['loja']].append((float(l['preco'].replace(',', '.')), l['link']))
    for (i, loja), ps in e.items():                  # encarte vence o site
        p, k = min(ps); R[i][loja] = dict(preco=p, link=k, fonte='encarte')
    for i, redes in R.items():
        s = sorted(x['preco'] for x in redes.values()); meio = s[len(s) // 2]
        for loja, x in redes.items():
            if not .45 <= x['preco'] / meio <= 2.2: avisos.append(f"preço fora da curva: {i} a R$ {x['preco']:.2f} em {loja} (as outras ficam perto de {meio:.2f})")
    return {b['id']: sorted(({'loja': k, **x} for k, x in R[b['id']].items()), key=lambda x: x['preco']) for b in bebidas if len(R[b['id']]) >= MINIMO}, avisos

def media(v): return sum(x['preco'] for x in v) / len(v)

if __name__ == '__main__':
    dia = sys.argv[1] if len(sys.argv) > 1 else ''
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', dia): sys.exit(__doc__)
    bebidas = json.loads((P / 'bebidas.json').read_text(encoding='utf-8'))
    f = f'lidos-bebidas-{dia}.csv'
    novo, avisos = precos(bebidas, le('precos-bebidas.csv'), le(f) if (P / f).exists() else [], dia)
    html = (P / 'index.html').read_text(encoding='utf-8')
    bloco = re.search(r'(<script type="application/json" id="dados-garrafa">)(.*?)(</script>)', html, re.S)
    antes = json.loads(bloco[2] or '{}').get('precos', {})
    for b in bebidas:
        i = b['id']
        if i not in novo: print(f'fora da página (menos de {MINIMO} redes): {i}')
        elif i in antes and abs(media(novo[i]) / media(antes[i]) - 1) > .25: avisos.append(f'{i}: média foi de {media(antes[i]):.2f} para {media(novo[i]):.2f}')
    if len(novo) < .7 * len(bebidas): avisos.append(f'só {len(novo)} de {len(bebidas)} rótulos têm {MINIMO} redes: a coleta pode ter falhado')
    for b in bebidas:
        if v := novo.get(b['id']): print(f"{b['id']:16} média {media(v):7.2f} | " + ', '.join(f"{x['loja']} {x['preco']:.2f}{'*' if x['fonte'] == 'encarte' else ''}" for x in v))
    print('* = encarte')
    for a in avisos: print('AVISO', a)
    if avisos and '--conferido' not in sys.argv:
        sys.exit('Página NÃO atualizada. Confira cada aviso na fonte; se estiver certo, rode de novo com --conferido.')
    dados = json.dumps({'dia': dia, 'precos': novo}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    (P / 'index.html').write_text(html[:bloco.start(2)] + dados + html[bloco.end(2):], encoding='utf-8')
    print(f'index.html atualizado com os preços de {dia}.')
