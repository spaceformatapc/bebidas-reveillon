#!/usr/bin/env python3
"""Baixa do BR Catálogos os encartes que valem em Campinas e lista as cervejas que o site já traz em texto.
Uso: python3 encartes.py [pasta]   (padrão: encartes/AAAA-MM-DD; não faz login nem compra)"""
import csv, html, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

B, H = 'https://brcatalogos.com.br', {'User-Agent': 'Mozilla/5.0'}
LOJAS = ['max-atacadista/loja-sp-campinas-jardim-das-bandeiras', 'giga-atacado/loja-sp-campinas',
         'paulistao-atacadista/loja-sp-campinas-cidade-satelite-iris', 'supermercados-sao-vicente/loja-sp-campinas-parque-prado',
         'assai/loja-sp-campinas-abolicao', 'atacadao/loja-sp-campinas-dom-pedro', 'roldao-atacadista/loja-sp-campinas',
         'savegnago', 'spani', 'supermercados-dalben', 'supermercados-pague-menos', 'tenda', 'arena-atacado']
FORA = r'-(?:rj|mg|pr|ce|ba|pe|go|df|rs|sc|es|mt|ms|pa|am|ma|rn|pb|al|se|pi)(?:-|$)|rio-de-janeiro|/pagina-|/loja-|savegnago/ofertas-sp-(?!campinas)|arena-atacado/ofertas-sp-(?!hortolandia|sumare)'
falhas = []

def baixa(u):
    for n in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=20).read()
        except Exception as e:
            if n == 2: falhas.append(f'{u} -> {e}')
            else: time.sleep(1)
    return b''

def encarte(caminho):
    t = baixa(B + caminho).decode('utf8', 'ignore')
    loja = caminho.split('/')[1]
    txt = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\1>', ' ', t))))
    titulo = (re.search(r'<title>([^<|]+)', t) or ['', ''])[1].strip()
    valido = (re.search(r'(?i)v[aá]lido (?:de|em|at)[^."<]{0,300}', txt) or [''])[0]
    pags = {}
    for h, n in re.findall(rf'assets/img/{loja}/([0-9a-f]{{32}})/(\d{{4}})\.webp', t): pags[h] = max(pags.get(h, 0), int(n))
    cervejas = list(dict.fromkeys(re.findall(r'(?:Cerveja|Chopp)[^$]{3,70}R\$ [\d.,]+(?: Pág\. \d+)?(?: R\$ [\d.,]+ app)?', txt)))
    h = max(pags, key=pags.get) if pags else None
    return dict(loja=loja, titulo=titulo, valido=valido, link=B + caminho, hash=h, paginas=pags.get(h, 0), cervejas=cervejas,
                campinas='campinas' in (caminho + titulo + valido).lower())

if __name__ == '__main__':
    pasta = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / 'encartes' / time.strftime('%Y-%m-%d'))
    pasta.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as ex:
        paginas = list(ex.map(lambda l: baixa(f'{B}/{l}').decode('utf8', 'ignore'), LOJAS))
        links = sorted({h for l, t in zip(LOJAS, paginas) for h in re.findall(rf'href="(/{l.split("/")[0]}/[^"#?]+)"', t) if not re.search(FORA, h)})
        E = list(ex.map(encarte, links))
        imgs = [(e, n) for e in E for n in range(1, min(e['paginas'], 12) + 1)]
        def salva(x):
            e, n = x; d = baixa(f"https://img.brcatalogos.com.br/assets/img/{e['loja']}/{e['hash']}/{n:04d}.webp")
            nome = f"{e['link'].split('/', 3)[3].replace('/', '--')}-p{n}.webp"
            if len(d) > 5000: (pasta / nome).write_bytes(d); return nome
        nomes = [n for n in ex.map(salva, imgs) if n]
    for l, t in zip(LOJAS, paginas):
        if not any(e['link'].startswith(f"{B}/{l.split('/')[0]}/") for e in E): print('SEM ENCARTE:', l.split('/')[0])
    for e in E:
        print(f"\n## {e['titulo']}\n   {e['valido'][:230]}\n   {e['link']} | {e['paginas']} páginas | {'cita Campinas' if e['campinas'] else 'NÃO cita Campinas: confira a lista de lojas na capa'}")
        for c in e['cervejas']: print('   -', c)
    print(f'\n{len(E)} encartes, {len(nomes)} imagens em {pasta}')
    for f in falhas: print('FALHA', f)
