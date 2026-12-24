"""Monta o bloco de fichas do index.html (nome, origem, uva, estilo, teor, cores da garrafa). Só roda quando a lista de bebidas muda.
Uso: python3 fichas.py   (lê bebidas.json e agentes/ficha-*.json)"""
import json, re
from pathlib import Path
P = Path(__file__).parent
G, C = '#23402c', '#e9f1ee'                                  # vidro verde escuro e transparente
AM, AB = '#b8641c', '#8a4413'                               # âmbar claro e escuro
# id: nome no rótulo (linhas separadas por |), vidro, rótulo, tinta, tampa ou cápsula
V = '''gatonegro;GATO|NEGRO;#1d2a20;#f4f0e6;#1d1d1d;#1d1d1d
santahelena;SANTA|HELENA;G;#f7efd9;#7a1626;#7a1626
concha;CONCHA|Y TORO;G;#f3ead2;#8a1f2b;#b98a2f
carolina;SANTA|CAROLINA;G;#ffffff;#9b1c2c;#9b1c2c
tarapaca;TARAPACÁ;G;#f1ece0;#31404f;#31404f
casillero;CASILLERO|DEL|DIABLO;#1c2b21;#1b1b1b;#e6c36a;#a3161f
toro;TORO DE|PIEDRA;G;#d9d2c2;#3a2c22;#3a2c22
marques;MARQUES|DE CASA|CONCHA;G;#f6f0df;#5b1a24;#5b1a24
diablo;DIABLO;#151515;#a3161f;#ffffff;#151515
trivento;TRIVENTO;G;#ffffff;#2d3f63;#2d3f63
trapiche;TRAPICHE;G;#f5f1e8;#8c2331;#8c2331
finjamos;FINJAMOS|DEMENCIA;G;#f5b942;#2a1a4a;#2a1a4a
cordero;CORDERO|CON PIEL|DE LOBO;G;#f7f7f4;#222222;#222222
nieto;BENJAMIN|NIETO;G;#efe6d2;#6b1f2e;#6b1f2e
mioloselecao;MIOLO|SELEÇÃO;G;#ffffff;#7c1d2f;#7c1d2f
mioloreserva;MIOLO|RESERVA;#1c2b21;#1f1f24;#e8d9b0;#1f1f24
aurora;AURORA|RESERVA;G;#f4ecd8;#1f4a3a;#b98a2f
valduga;CASA|VALDUGA;G;#ffffff;#4b2a1a;#4b2a1a
patanegra;PATA|NEGRA;#1c2b21;#1a1a1a;#d9b25a;#1a1a1a
casalgarcia;CASAL|GARCIA;#bfe0dc;#ffffff;#1d5aa6;#1d5aa6
bonsventos;BONS|VENTOS;#d9e2b4;#ffffff;#2f7a86;#2f7a86
lambrusco;CELLA|LAMBRUSCO;G;#f2dfd4;#8c1f3a;#8c1f3a
saltonbrut;SALTON|BRUT;#21422c;#ffffff;#1f3d6b;#c9a44a
saltonmoscatel;SALTON|MOSCATEL;#21422c;#fbe3ea;#a0305a;#e39ab4
garibaldiprosecco;GARIBALDI|PROSECCO;#21422c;#f4f0e2;#2b5d46;#2b5d46
garibaldimoscatel;GARIBALDI|MOSCATEL;#21422c;#f4f0e2;#a5552a;#d58a4a
auroramoscatel;AURORA|MOSCATEL;#21422c;#ffffff;#b07a1e;#d9b25a
perini;CASA PERINI|MOSCATEL;#21422c;#efe9f5;#5b3a86;#5b3a86
chandonbrut;CHANDON|BRUT;#1b3526;#f3e7c4;#1b1b1b;#d9b25a
chandonpassion;CHANDON|PASSION;#f3b9bd;#ffffff;#c2365f;#c2365f
passport;PASSPORT;#6f7a24;#f2e7b8;#7a1a1a;#7a1a1a
redlabel;JOHNNIE|WALKER|RED;AM;#c4161c;#ffffff;#c4161c
jack;JACK|DANIEL’S;AB;#151515;#ffffff;#151515
whitehorse;WHITE|HORSE;AM;#f7f3e6;#1f3d6b;#1f3d6b
finest;BALLANTINE’S|FINEST;AM;#f4ecd4;#5a2a14;#8a1f2b
ballantines;BALLANTINE’S|10 ANOS;AM;#f4ecd4;#1f3d6b;#1f3d6b
chivas;CHIVAS|REGAL 12;AM;#f3ead0;#6b2a3a;#c0c4c8
oldparr;OLD PARR|12;#7a3c12;#e7cf9a;#3a1c0c;#b98a2f
jackhoney;JACK|DANIEL’S|HONEY;#d38a1f;#f6e3b0;#3a2208;#151515
buchanans;BUCHANAN’S|12;#2f5a34;#f3e7c4;#7a1626;#7a1626
gold;JOHNNIE|WALKER|GOLD;#d9a53a;#f6e7b8;#5a3a08;#c9962c
woodford;WOODFORD|RESERVE;AB;#efe0c0;#3a1c0c;#6b3a1a
orloff;ORLOFF;C;#ffffff;#1d3f8a;#c4161c
smirnoff;SMIRNOFF;C;#c4161c;#ffffff;#c4161c
skyy;SKYY;#1b4fb0;#1b4fb0;#ffffff;#c9ced4
absolut;ABSOLUT;C;#e9f1ee;#1d3f9a;#c9ced4
rocks;ROCK’S;#f4b6c4;#ffffff;#b3264f;#1f1f24
seagers;SEAGERS|GIN;C;#ffffff;#1f5a3a;#1f5a3a
beefeater;BEEFEATER;C;#ffffff;#c4161c;#c4161c
tanqueray;TANQUERAY;#2f7a4a;#f3ecd6;#b3161f;#c0c4c8
bacardi;BACARDÍ;C;#ffffff;#1b1b1b;#b3161f
montilla;MONTILLA;#c88a3a;#f6e7c0;#7a2a12;#7a2a12
cuervo;JOSE|CUERVO;#dca13c;#f6ecd0;#7a1a1a;#c9962c
saofrancisco;SÃO|FRANCISCO;#d8a64a;#ffffff;#8a4a12;#8a4a12
cabare;CABARÉ|AMBURANA;#c98a34;#1f1a16;#e6c36a;#1f1a16
salinas;SALINAS|UMBURANA;#d39a45;#f6efdc;#2f6a3a;#2f6a3a
aperol;APEROL;#ff6a1f;#ffffff;#e2500a;#1f3d6b
campari;CAMPARI;#d3141f;#ffffff;#1f3d6b;#1f3d6b
cynar;CYNAR;#4a2416;#c4161c;#ffffff;#c4161c
martini;MARTINI;#cfe0b8;#ffffff;#c4161c;#1b1b1b
amarula;AMARULA;#5a3018;#f0dfbf;#5a3018;#c9962c
licor43;LICOR 43;#f0b429;#ffffff;#c4161c;#c4161c'''
cor = {l.split(';')[0]: l.split(';')[1:] for l in V.split('\n')}
N = json.loads((P / 'ajustes.json').read_text()) if (P / 'ajustes.json').exists() else {}
achado = {x['id']: x for f in sorted((P / 'agentes').glob('ficha-*.json')) for x in json.loads(f.read_text())}
def pct(t): return None if t is None else (str(t) if '%' in str(t) else str(t).replace('.', ',').removesuffix(',0') + '%')
def nota(n): return None if not n else str(n).replace('.', ',')
F = []
for b in json.loads((P / 'bebidas.json').read_text()):
    a = {**achado.get(b['id'], {}), **N.get(b['id'], {})}; r, *c = cor[b['id']]
    c = [{'G': G, 'C': C, 'AM': AM, 'AB': AB}.get(x, x) for x in c]
    n = a.get('vivino_avaliacoes')
    F.append({k: v for k, v in dict(id=b['id'], secao=b['secao'], tipo=b['tipo'], nome=b['nome'], ml=b['ml'], pais=a.get('pais'), uva=a.get('uva'), docura=a.get('docura'), estilo=a.get('estilo'),
              teor=pct(a.get('teor')), nota=nota(a.get('vivino_nota')), aval=f'{int(n):,}'.replace(',', '.') if n else None, rotulo=r.split('|'), cor=c).items() if v is not None})
h = (P / 'index.html').read_text()
h = re.sub(r'(<script type="application/json" id="fichas">).*?(</script>)', lambda m: m[1] + '[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in F).replace('<', '\\u003c') + '\n]' + m[2], h, flags=re.S)
(P / 'index.html').write_text(h)
print(len(F), 'fichas; sem país ou teor:', [x['id'] for x in F if 'pais' not in x or 'teor' not in x])
