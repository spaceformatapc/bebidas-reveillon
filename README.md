# Bebidas do réveillon

Compara 14 cervejas, 22 vinhos, 8 espumantes e 32 destilados e licores pelo preço médio nos mercados de Campinas, e faz a conta de quanto o grupo precisa levar.

**Abrir: https://spaceformatapc.github.io/bebidas-reveillon/**

A página é um arquivo só, então também funciona baixando o `index.html`.

## Personalizar

No topo de cada aba dá para mudar:

- **Pessoas**: vale para todas as abas.
- **Quanto por pessoa**: fardos, taças ou doses.
- **Tamanho**: latas por fardo, ou ml da taça e da dose.

O navegador guarda os números. Eles também vão no endereço, então o link já abre com a conta pronta:

    https://spaceformatapc.github.io/bebidas-reveillon/#cervejas?pessoas=12&cada=3&medida=12
    https://spaceformatapc.github.io/bebidas-reveillon/#vinhos?pessoas=8&cada=5&medida=150

As abas são `cervejas`, `vinhos`, `espumantes` e `destilados`. Para mudar os valores iniciais, edite `par` e `PES` no script do `index.html`.

## Atualizar os preços

Precisa só de Python 3. Troque a data pela do dia.

    python3 coletar.py                       # cervejas nos sites
    python3 coletar_bebidas.py               # vinhos e destilados nos sites
    python3 encartes.py                      # baixa os encartes em encartes/<data>
    python3 montar.py 2026-12-26             # atualiza as cervejas no index.html
    python3 montar_bebidas.py 2026-12-26     # atualiza o resto no index.html

Antes dos dois últimos, anote os preços dos encartes em `lidos-<data>.csv` (cervejas) e `lidos-bebidas-<data>.csv` (o resto), no formato dos arquivos de 23/12. Se um preço parecer errado, o script avisa e não mexe na página. Depois de conferir na fonte, rode de novo com `--conferido`.

## Como a média é feita

Entra um preço por rede, e o encarte vale mais que o site. Preço de clube, aplicativo ou cartão da loja fica de fora. Vinhos e destilados precisam de pelo menos três redes para aparecer.

## Arquivos

| Arquivo | O que tem |
|---|---|
| `index.html` | a página, com os preços dentro |
| `bebidas.json` | rótulos de vinho, espumante e destilado, com código de barras |
| `ajustes.json`, `agentes/ficha-*.json` | origem, uva, estilo e teor; `fichas.py` leva para a página |
| `lidos-*.csv` | preços lidos nos encartes |
| `catalogo-*.csv` | todas as cervejas encontradas em 23/12/2026, sem filtro |
| `cruzar.py`, `fichas_lojas.py` | conferência de leituras e busca de fichas nas lojas |

Preço muda e estoque acaba: confirme na loja antes de comprar. Se beber, não dirija.
