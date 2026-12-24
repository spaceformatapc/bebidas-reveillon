#!/usr/bin/env python3
"""Junta os preços dos sites com os lidos nos encartes, calcula o preço médio de cada cerveja e atualiza index.html.
Uso: python3 montar.py AAAA-MM-DD [--conferido]

Lê precos-sites.csv (gerado por coletar.py) e lidos-AAAA-MM-DD.csv (encartes, preenchido à mão), com as colunas
  loja;produto;ml;preco_por_lata;condicao;valido_ate;link      (valido_ate em AAAA-MM-DD; condicao vazia = preço para todos)
Grava catalogo-AAAA-MM-DD.csv e troca só o bloco de dados do index.html. Se algo parecer errado, para sem mexer na página."""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from coletar import COLUNAS, linha

P = Path(__file__).parent
# a ordem importa: a primeira que casar fica com o produto
CERVEJAS = [('original', r'^(?!.*(heineken|skol|brahma|stella|corona|budweiser|spaten|amstel|petra)).*\boriginal\b'), ('duplo', r'brahma.*duplo'),
            ('brahma', r'brahma'), ('imperio', r'imp[eé]rio(?!.*helles)'), ('petra', r'\bpetra\b'), ('skol', r'\bskol\b'), ('antarctica', r'ant[aá]rc?tica'),
            ('budweiser', r'budweiser'), ('amstel', r'amstel'), ('spaten', r'spaten'), ('eisenbahn', r'eisenbahn'), ('heineken', r'heineken'),
            ('stella', r'stella'), ('corona', r'corona')]
OUTRA = r'zero|cero|sem [aá]lcool|0[.,]0|ultra|ultimate|gold|gl[uú]ten|malzbier|unfiltered|\bipa\b|pale ?ale|weiss|weizen|session|black|escura|beats|long ?neck|\bln\b|garrafa|vidro'
RESTRITO = r'clube|\bapp\b|cart[aã]o|cadastro|cliente|s[oó]ci|cpf'

def le(nome):
    with open(P / nome, encoding='utf-8-sig') as f: return list(csv.DictReader(f, delimiter=';'))

def qual(produto):
    n = produto.lower()
    return None if re.search(OUTRA, n) else next((i for i, r in CERVEJAS if re.search(r, n)), None)

def medias(sites, lidos, dia):
    preco, avisos = defaultdict(dict), []           # cerveja -> rede -> {preco, link, fonte}
    por_site = defaultdict(lambda: defaultdict(list))
    for l in sites:
        local = l['unidade'].lower()
        if l['ml'] != '350' or l['embalagem'] in ('long neck', 'garrafa', 'barril') or l['loja'] == 'Tenda': continue
        if l['loja'] == 'Atacadão' and 'campinas' not in local: continue
        if c := qual(l['produto']): por_site[c, l['loja']][l['produto'], l['link']].append(float(l['preco_por_unidade']))
    for (c, loja), produtos in por_site.items():
        # dentro da rede vale o preço da maioria das unidades; entre fardo e avulsa, o menor
        op = []
        for (_, link), v in produtos.items():
            n = Counter(v); op.append((min(n, key=lambda p: (-n[p], p)), link))
        p, link = min(op); preco[c][loja] = dict(preco=p, link=link, fonte='site')
    encarte = defaultdict(list)
    for l in lidos:
        p = float(l['preco_por_lata'].replace(',', '.'))
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', l['valido_ate']): avisos.append(f"valido_ate inválido: {l}"); continue
        if l['ml'] != '350' or l['valido_ate'] < dia or re.search(RESTRITO, l['condicao'].lower()): continue
        if c := qual(l['produto']): encarte[c, l['loja']].append((p, l['link']))
    for (c, loja), v in encarte.items():            # encarte vence o site
        p, link = min(v); preco[c][loja] = dict(preco=p, link=link, fonte='encarte')
    for c, redes in preco.items():
        for loja, x in redes.items():
            if not 1.5 <= x['preco'] <= 12: avisos.append(f"preço estranho: {c} a R$ {x['preco']:.2f} em {loja}")
    return {c: sorted(({'loja': k, **v} for k, v in preco[c].items()), key=lambda x: x['preco']) for c, _ in CERVEJAS if preco[c]}, avisos

def media(v): return sum(x['preco'] for x in v) / len(v)

if __name__ == '__main__':
    dia = sys.argv[1] if len(sys.argv) > 1 else ''
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', dia): sys.exit(__doc__)
    sites, lidos = le('precos-sites.csv'), le(f'lidos-{dia}.csv')
    novo, avisos = medias(sites, lidos, dia)
    html = (P / 'index.html').read_text(encoding='utf-8')
    bloco = re.search(r'(<script type="application/json" id="dados-cerveja">)(.*?)(</script>)', html, re.S)
    antes = json.loads(bloco[2] or '{}').get('precos', {})
    for c, _ in CERVEJAS:
        if len(novo.get(c, [])) < 3: avisos.append(f'{c}: só {len(novo.get(c, []))} rede(s), a média fica fraca')
        if c in antes and c in novo and abs(media(novo[c]) / media(antes[c]) - 1) > .2: avisos.append(f'{c}: média foi de {media(antes[c]):.2f} para {media(novo[c]):.2f}')
    for c, v in sorted(novo.items(), key=lambda x: media(x[1])):
        print(f"{c:11} média {media(v):.2f} em {len(v)} redes | " + ', '.join(f"{x['loja']} {x['preco']:.2f}{'*' if x['fonte'] == 'encarte' else ''}" for x in v))
    print('* = encarte')
    todas = [{**dict.fromkeys(COLUNAS, ''), **l, 'condicao': ''} for l in sites]
    for l in lidos:
        x = linha(l['loja'], 'Campinas', l['produto'], float(l['preco_por_lata'].replace(',', '.')), l['link'], 'encarte', l['valido_ate'])
        ml = l['ml'] or x['ml']
        todas.append({**x, 'embalagem': 'lata', 'ml': ml, 'unidades_no_pack': 1, 'preco_por_unidade': x['preco_do_pack'],
                      'preco_por_litro': f"{float(x['preco_do_pack']) / float(ml) * 1000:.2f}" if ml else '', 'condicao': l['condicao']})
    todas.sort(key=lambda l: float(l['preco_por_litro'] or 9e9))
    with open(P / f'catalogo-{dia}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, COLUNAS + ['condicao'], delimiter=';'); w.writeheader(); w.writerows(todas)
    for a in avisos: print('AVISO', a)
    if avisos and '--conferido' not in sys.argv:
        sys.exit('Página NÃO atualizada. Confira cada aviso na fonte; se estiver certo, rode de novo com --conferido.')
    dados = json.dumps({'dia': dia, 'precos': novo}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    (P / 'index.html').write_text(html[:bloco.start(2)] + dados + html[bloco.end(2):], encoding='utf-8')
    print(f'index.html atualizado com os preços de {dia}.')
