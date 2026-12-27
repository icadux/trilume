"""Os efeitos de luz. Cada um recebe x (posicao de 0 a 1), v (tempo ja com a velocidade), as duas cores e devolve n cores de 0 a 255."""
import math
import numpy as np
TAU = 2 * np.pi
def frac(a): return a - np.floor(a)
def tri(v): return 1 - abs(2 * (v % 1) - 1)
def suave(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
def acaso(a, b=0): return frac(np.sin(np.asarray(a, np.float64) * 12.9898 + b * 78.233) * 43758.5453)
def matiz(h): h = frac(np.atleast_1d(np.asarray(h, np.float64)))[:, None] * 6; return np.clip(np.abs((h + np.array([0, 4, 2])) % 6 - 3) - 1, 0, 1) * 255
def col(a): return np.asarray(a)[:, None]
def lisa(c, n): return np.tile(np.asarray(c, np.float64), (n, 1))
def mistura(a, b, k): return a * (1 - k) + b * k

# ---- basicos
def fixa(x, v, c, d): return lisa(c, len(x))
def apagado(x, v, c, d): return np.zeros((len(x), 3))
def respirar(x, v, c, d): return lisa(c * (.06 + .94 * (.5 - .5 * math.cos(v * 4)) ** 1.6), len(x))
def pulso(x, v, c, d):
    p = v * 1.1 % 1; b = math.exp(-((p - .12) / .06) ** 2) + .65 * math.exp(-((p - .34) / .08) ** 2)
    return lisa(c * min(1, .12 + .88 * b), len(x))
def troca(x, v, c, d): return lisa(mistura(c, d, .5 - .5 * math.cos(v * 2.4)), len(x))
def degrade(x, v, c, d): return mistura(c, d, col(suave(x)))
# ---- movimento
def onda(x, v, c, d): return mistura(d, c, col(.5 + .5 * np.sin((x - v) * TAU)))
def meteoro(x, v, c, d): return c * col(np.exp(-frac(v * 1.2 - x) * 7))
def projeteis(x, v, c, d):
    p = frac(v * 1.6 - x) * 4; k = np.floor(frac(v * 1.6 - x) * 4); return np.where(col(k % 2 < 1), c, d) * col(np.where(frac(p) < .32, 1 - frac(p) / .32 * .6, 0))
def faixa(x, p, larg=.09): return np.exp(-((x - p) / larg) ** 2)
def varredura(x, v, c, d): return c * col(faixa(x, .06 + .88 * tri(v * .8)))
def cruzar(x, v, c, d): p = .06 + .88 * tri(v * .7); return np.clip(c * col(faixa(x, p)) + d * col(faixa(x, 1 - p)), 0, 255)
def encher(x, v, a, b): return np.where(col(x < v % 1), a, b)
def preencher(x, v, c, d): v *= 1.1; par = int(v) % 2; return encher(x, v, (c, d)[par], (d, c)[par])
def encher_apagar(x, v, c, d): v *= 1.3; k = x < v % 1; return c * col(k if int(v) % 2 == 0 else ~k)
def abrir(x, v, c, d): return preencher(np.abs(x - .5) * 2, v, c, d)
def acender(x, v, c, d): return mistura(c, d, col(x)) * col(suave((1.15 * (.5 - .5 * math.cos(v * 3)) - x) / .15))
def _pilha(x, v, cor, m=8):
    q = v * 9 % (m * (m + 1) / 2 + m); a = np.zeros((len(x), 3)); j = 0
    while j < m and q >= m - j: q -= m - j; j += 1
    b = np.minimum(np.floor(x * m), m - 1)
    if j < m:
        ok = b >= m - j; a[ok] = cor(m - 1 - b[ok]); anda = np.floor(q); a[b == anda] = cor(np.array([j]))[0]; return a
    return cor(m - 1 - b) * max(0, 1 - q / m)
def _duas(c, d): return lambda k: np.where(col(np.asarray(k) % 2 < 1), c, d)
def empilhar(x, v, c, d): return _pilha(x, v, _duas(c, d))
def _cartas(x, v, cor, m=6):
    v *= 1.4; k = math.floor(v); b = np.floor(x * m); f = suave((v - k) * 2.2 - .4 * acaso(b, 3)); return mistura(cor(b, k), cor(b, k + 1), col(f))
def cartas(x, v, c, d): return _cartas(x, v, lambda b, k: np.where(col(acaso(b, k) < .5), c, d))
def _ordem(n): r = np.empty(n); r[np.argsort(acaso(np.arange(n), 7))] = np.arange(n); return r / n
def sequencia(x, v, c, d): v *= .9; par = int(v) % 2; return np.where(col(_ordem(len(x)) < v % 1 * 1.1), (c, d)[par], (d, c)[par])
def pendulo(x, v, c, d):
    s = math.sin(v * 7); a = d * col(np.abs(x - .5) < .2)
    return np.maximum(a, np.clip(c * col(faixa(x, .25 + min(s, 0) * .2, .05) + faixa(x, .75 + max(s, 0) * .2, .05)), 0, 255))
def estrelas(x, v, c, d):
    i = np.arange(len(x)); p = v * 1.3 + acaso(i, 1) * 9; b = np.where(acaso(i, np.floor(p)) > .72, np.sin(np.pi * frac(p)) ** 2, 0); return np.maximum(d * .07, c * col(b))
def chuva(x, v, c, d):
    a = np.zeros(len(x))
    for g in range(4): p = v * (1 + .35 * g) + g * .37; k = math.floor(p); a = np.maximum(a, np.exp(-np.maximum(p - k - x + .12 * acaso(k, g), 0) * 22) * (x < p - k + .02))
    return np.maximum(d * .06, c * col(a))
# ---- arco-iris
def arco(x, v, c, d): return matiz(x - v * .6)
def ciclo(x, v, c, d): return lisa(matiz(v * .35)[0], len(x))
def blocos(x, v, c, d): return matiz(np.floor(frac(x - v * .4) * 8) / 8)
def orgulho(x, v, c, d): return matiz(x * 1.3 + .16 * np.sin(x * 9 + v * 2) + v * .3) * col(.6 + .4 * np.sin(x * 14 - v * 5))
def onda_arco(x, v, c, d): return matiz(x * .5 + v * .25) * col(.12 + .88 * (.5 + .5 * np.sin((x * 2 - v * 1.4) * TAU)))
def meteoro_arco(x, v, c, d): return matiz(x + v * .3) * col(np.exp(-frac(v * 1.2 - x) * 6))
def varredura_arco(x, v, c, d): return matiz(x + v * .2) * col(faixa(x, .06 + .88 * tri(v * .8), .12))
def _passo(k): return matiz(k * .137)[0]
def preencher_arco(x, v, c, d): v *= 1.1; k = math.floor(v); return encher(x, v, _passo(k + 1), _passo(k))
def abrir_arco(x, v, c, d): return preencher_arco(np.abs(x - .5) * 2, v, c, d)
def empilhar_arco(x, v, c, d): return _pilha(x, v, lambda k: matiz(np.asarray(k) / 8))
def cartas_arco(x, v, c, d): return _cartas(x, v, lambda b, k: matiz(acaso(b, k)))
# ---- climas
def hexa(*cs): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in cs], np.float64)
CLIMAS = dict(nuvens=hexa('0a3cff', '2f8bff', 'cfe8ff', '4aa0ff', '0a3cff', '0628a8'), oceano=hexa('001a5c', '0050c8', '00b4e6', '6ff2ff', '0090b0', '00307a'),
              floresta=hexa('0a4a00', '2fae10', 'a6e22a', '20c060', '006a3a', '3a7a00'), lava=hexa('3a0000', 'd01000', 'ff5a00', 'ffb020', 'ff3000', '700000'),
              festa=hexa('8000d0', 'e0008a', 'ff2020', 'ff9000', 'e0c000', 'ff0060'), eva=hexa('7a00ff', '7a00ff', '3cff00', '6a00d8', '8a10ff', '20c800'),
              sol=hexa('ff6a00', 'ffa800', 'ffd860', 'fff0b0', 'ffb000', 'ff8000'), aurora=hexa('00ff90', '00c8a0', '2060ff', '8a20ff', '20ffb0', '004a60'))
def paleta(p, q): q = frac(q) * len(p); i = np.floor(q).astype(int) % len(p); return mistura(p[i], p[(i + 1) % len(p)], col(suave(q - np.floor(q))))
def clima(nome, zoom=.7, mexe=.16):
    p = CLIMAS[nome]; return lambda x, v, c, d: paleta(p, x * zoom + mexe * np.sin(x * 5 + v * 1.7) + v * .28) * col(.82 + .18 * np.sin(x * 11 - v * 2.6))
def fogo(x, v, c, d):
    r = .5 + .22 * np.sin(x * 9 - v * 11) + .16 * np.sin(x * 23 - v * 19 + 1) + .12 * np.sin(x * 41 - v * 29 + 2)
    q = np.clip(1.25 - x * .9 + (r - .5) * 1.1, 0, 1); return np.stack([255 * np.minimum(1, q * 1.7), 190 * np.clip(q * 1.5 - .5, 0, 1) ** 1.4, 60 * np.clip(q * 3 - 2.3, 0, 1)], 1)
def surpresa(x, v, c, d):
    q = v / 3; k = math.floor(q); f = float(suave((q - k - .88) / .12)); a = SORTEIO[k % len(SORTEIO)](x, v, c, d)
    return a if not f else mistura(a, SORTEIO[(k + 1) % len(SORTEIO)](x, v, c, d), f)
SORTEIO = (onda, meteoro_arco, clima('aurora'), abrir, orgulho, clima('oceano'), cruzar, blocos)

# id: nome, grupo, quantas cores a pessoa escolhe, o que placa e memorias fazem (respirar, arco, uma cor, ou None = cor fixa), funcao
LISTA = {
    'fixa': ('Fixa', 'Básicos', 1, None, fixa), 'tela': ('Cores da tela', 'Básicos', 0, None, None), 'degrade': ('Duas cores', 'Básicos', 2, None, degrade),
    'troca': ('Troca suave', 'Básicos', 2, None, troca), 'pulso': ('Coração', 'Básicos', 1, 'respirar', pulso), 'respirar': ('Respirar', 'Básicos', 1, 'respirar', respirar),
    'surpresa': ('Surpresa', 'Básicos', 2, 'arco', surpresa), 'apagado': ('Apagada', 'Básicos', 0, None, apagado),
    'onda': ('Onda', 'Movimento', 2, None, onda), 'meteoro': ('Meteoro', 'Movimento', 1, None, meteoro), 'varredura': ('Varredura', 'Movimento', 1, None, varredura),
    'cruzar': ('Cruzar', 'Movimento', 2, None, cruzar), 'preencher': ('Preencher', 'Movimento', 2, None, preencher), 'encher_apagar': ('Encher e apagar', 'Movimento', 1, None, encher_apagar),
    'abrir': ('Abrir do meio', 'Movimento', 2, None, abrir), 'acender': ('Subir e descer', 'Movimento', 2, None, acender), 'empilhar': ('Empilhar', 'Movimento', 2, None, empilhar),
    'cartas': ('Cartas', 'Movimento', 2, None, cartas), 'projeteis': ('Projéteis', 'Movimento', 2, None, projeteis), 'sequencia': ('Ponto a ponto', 'Movimento', 2, None, sequencia),
    'pendulo': ('Pêndulo', 'Movimento', 2, None, pendulo), 'estrelas': ('Estrelas', 'Movimento', 2, None, estrelas), 'chuva': ('Chuva', 'Movimento', 2, None, chuva),
    'arco': ('Arco-íris', 'Arco-íris', 0, 'arco', arco), 'ciclo': ('Ciclo', 'Arco-íris', 0, 'arco', ciclo), 'blocos': ('Blocos', 'Arco-íris', 0, 'arco', blocos),
    'orgulho': ('Ondulado', 'Arco-íris', 0, 'arco', orgulho), 'onda_arco': ('Onda colorida', 'Arco-íris', 0, 'arco', onda_arco), 'meteoro_arco': ('Meteoro colorido', 'Arco-íris', 0, 'arco', meteoro_arco),
    'varredura_arco': ('Varredura colorida', 'Arco-íris', 0, 'arco', varredura_arco), 'preencher_arco': ('Preencher colorido', 'Arco-íris', 0, 'arco', preencher_arco),
    'abrir_arco': ('Abrir colorido', 'Arco-íris', 0, 'arco', abrir_arco), 'empilhar_arco': ('Empilhar colorido', 'Arco-íris', 0, 'arco', empilhar_arco), 'cartas_arco': ('Cartas coloridas', 'Arco-íris', 0, 'arco', cartas_arco),
    'nuvens': ('Nuvens', 'Climas', 0, '#2f8bff', clima('nuvens')), 'oceano': ('Oceano', 'Climas', 0, '#0090e6', clima('oceano')), 'floresta': ('Floresta', 'Climas', 0, '#2fc020', clima('floresta')),
    'sol': ('Ensolarado', 'Climas', 0, '#ffa000', clima('sol')), 'lava': ('Lava', 'Climas', 0, '#ff3000', clima('lava')), 'fogo': ('Fogo', 'Climas', 0, '#ff5000', fogo),
    'festa': ('Festa', 'Climas', 0, '#ff0060', clima('festa', 1)), 'eva': ('EVA', 'Climas', 0, '#7a00ff', clima('eva', 1)), 'aurora': ('Aurora', 'Climas', 0, '#00ff90', clima('aurora')),
}
VISIVEIS = ['fixa', 'tela', 'degrade', 'troca', 'onda', 'meteoro', 'cruzar', 'abrir', 'empilhar', 'arco', 'orgulho', 'meteoro_arco', 'oceano', 'fogo', 'aurora']
def ritmo(vel): return .04 + vel / 100 * .9
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64)
def _tela(x, v, z):
    p = np.abs(frac(x + v * .12) * 2 - 1) * 7; i = p.astype(int); f = col(p - i); return z[i] * (1 - f) + z[np.minimum(i + 1, 7)] * f
def pintar(l, v, zonas, n=None, trecho=(0, 1)):
    """trecho: que parte do gabinete esta peca ocupa, para o efeito passar de uma peca para a outra"""
    n = n or l['leds']; x = np.arange(n) / n; e = l['efeito']; f = LISTA[e][4]
    if l['inverter']: x = x[::-1]
    x = trecho[0] + (trecho[1] - trecho[0]) * x
    a = _tela(x, v, zonas) if f is None else f(x, v, rgb(l['cor']), rgb(l['cor2']))
    return a * (l['brilho'] / 100)
def amostras(cor, cor2, zonas, larg=36, quadros=96, fps=12):
    """uma linha por quadro, um bloco por efeito: a janela anima as amostras com isso"""
    l = dict(cor=cor, cor2=cor2, brilho=100, inverter=False)
    return np.clip(np.stack([pintar(dict(l, efeito=e), 20 + q / fps * .6, zonas, larg) for e in LISTA for q in range(quadros)]), 0, 255).astype(np.uint8)
