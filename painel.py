"""Trilume: luzes da controladora, tela do water cooler e luzes da ASUS num programa so."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import colorsys, copy, ctypes, io, json, math, re, shutil, subprocess, sys, threading, time, traceback, urllib.parse, uuid, winreg
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
from PIL import Image, ImageEnhance
import efeitos, janela, pecas
AQUI = pecas.AQUI; DADOS = os.path.join(AQUI, 'dados'); MIDIA = os.path.join(DADOS, 'midia'); CFG = os.path.join(DADOS, 'config.json')
PORTA = 47815; LADO = 480; FPS = 24; MAX_S = 60
os.makedirs(MIDIA, exist_ok=True)
SAIDA = dict(leds=126, efeito='fixa', cor='#7800ff', cor2='#00b4ff', brilho=80, vel=35, inverter=False)
ACERTO = dict(r=100, g=100, b=100, pureza=0, brilho=100)
COLS, LINS = 5, 3  # o mapa do gabinete; lugar = coluna, linha e quantas colunas ocupa
PADRAO = dict(ligado=True, continuo=False, luzes=[dict(SAIDA, nome=f'Saída {i + 1}', lugar=[i % COLS, i // COLS, 1]) for i in range(8)] + [dict(SAIDA, nome='Placa e memórias', lugar=[3, 1, 1])],
              tela=dict(midia=None, brilho=80, giro=0, ajuste='preencher'), perfis={}, salvo=None, efeitos=list(efeitos.VISIVEIS),
              acerto={p + x: dict(ACERTO) for p in pecas.PARTES for x in ('', '_claro')})
trava = threading.RLock(); parar = threading.Event()
estado = dict(luzes='conectando', tela='conectando', asus='conectando', importando=0, erro='')
cores_tela = np.full((8, 3), 60, np.float32); identificar = [None, 0, False]; prova = {}; quadro_atual = [None]

def log(*a):
    try:
        with open(os.path.join(DADOS, 'painel.log'), 'a', encoding='utf8') as f: print(time.strftime('%d/%m %H:%M:%S'), *a, file=f)
    except OSError: pass

def carregar():
    c = copy.deepcopy(PADRAO)
    try:
        with open(CFG, encoding='utf8') as f: s = json.load(f)
        c['ligado'] = bool(s['ligado']); c['continuo'] = bool(s.get('continuo')); c['tela'].update(s['tela']); c['perfis'] = s['perfis']; c['salvo'] = s.get('salvo'); c['efeitos'] = [e for e in s.get('efeitos', c['efeitos']) if e in efeitos.LISTA]
        for a, b in zip(c['luzes'], s['luzes']): a.update(b)
        for p, a in s.get('acerto', {}).items(): mudar_acerto(c['acerto'][p], a)
    except FileNotFoundError: pass
    except (ValueError, KeyError, TypeError) as e:
        log('config ilegivel, guardei uma copia', e); shutil.copy(CFG, CFG + '.ruim')
    return c
def salvar():
    with trava: t = json.dumps(cfg, ensure_ascii=False, indent=1); sujo[0] = 0
    with open(CFG + '.novo', 'w', encoding='utf8') as f: f.write(t)
    os.replace(CFG + '.novo', CFG)

def num(v, a, b): return max(a, min(b, int(v)))
def cor_ok(v):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', str(v)): raise ValueError('cor inválida')
    return v.lower()
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mudar_luz(l, d):
    for c, v in d.items():
        if c == 'efeito' and v in efeitos.LISTA: l[c] = v
        elif c in ('cor', 'cor2'): l[c] = cor_ok(v)
        elif c in ('brilho', 'vel'): l[c] = num(v, 0, 100)
        elif c == 'leds': l[c] = num(v, 1, 126)
        elif c == 'inverter': l[c] = bool(v)
        elif c == 'lugar': w = num(v[2], 1, 3); l[c] = [num(v[0], 0, COLS - w), num(v[1], 0, LINS - 1), w]
        elif c == 'nome': l[c] = str(v).strip()[:30] or l[c]
def mudar_acerto(a, d):
    for c, v in d.items():
        if c in ('r', 'g', 'b', 'brilho'): a[c] = num(v, 0, 200)
        elif c == 'pureza': a[c] = num(v, 0, 100)
cfg = carregar(); sujo = [0]
def mudar_tela(d):
    t = cfg['tela']
    if 'midia' in d and (d['midia'] is None or meta(d['midia'])): t['midia'] = d['midia']
    if 'brilho' in d: t['brilho'] = num(d['brilho'], 5, 100)
    if 'giro' in d: t['giro'] = num(d['giro'], 0, 270) // 90 * 90
    if d.get('ajuste') in ('preencher', 'caber'): t['ajuste'] = d['ajuste']

# ---------------------------------------------------------------- midias
def pasta(m):
    if not re.fullmatch(r'[0-9a-f]{12}', str(m)): raise ValueError('mídia inválida')
    return os.path.join(MIDIA, m)
def meta(m):
    try:
        with open(os.path.join(pasta(m), 'meta.json'), encoding='utf8') as f: return json.load(f)
    except (OSError, ValueError): return None
def vivas(a):
    """deixa as cores da imagem mais fortes, para o LED nao ficar esbranquicado"""
    a = a.astype(np.float32); mn, mx = a.min(-1, keepdims=True), a.max(-1, keepdims=True)
    s = (a - mn * .85); return s / np.maximum(s.max(-1, keepdims=True), 1) * np.maximum(mx, 40)
def converter(m, ajuste):
    d = pasta(m); alvo = os.path.join(d, ajuste + '.mjpeg')
    if os.path.exists(alvo): return alvo
    orig = os.path.join(d, meta(m)['arquivo']); tmp = alvo + '.tmp'
    if orig.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.webp')):
        im = Image.open(orig).convert('RGBA'); f = (max if ajuste == 'preencher' else min)(LADO / im.width, LADO / im.height)
        im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
        base = Image.new('RGB', (LADO, LADO)); base.paste(im, ((LADO - im.width) // 2, (LADO - im.height) // 2), im); base.save(tmp, 'JPEG', quality=93)
    else:
        vf = (f'fps={FPS},scale={LADO}:{LADO}:force_original_aspect_ratio=increase,crop={LADO}:{LADO}' if ajuste == 'preencher' else
              f'fps={FPS},scale={LADO}:{LADO}:force_original_aspect_ratio=decrease,pad={LADO}:{LADO}:(ow-iw)/2:(oh-ih)/2')
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-threads', '4', '-t', str(MAX_S), '-i', orig, '-an', '-vf', vf + ',format=yuvj420p',
                            '-c:v', 'mjpeg', '-q:v', '3', '-f', 'mjpeg', tmp], capture_output=True, creationflags=pecas.SEM_JANELA | 0x4000)
        if r.returncode or not os.path.getsize(tmp): raise ValueError('não consegui abrir esse arquivo')
    os.replace(tmp, alvo); return alvo
def quadros(m, ajuste):
    with open(converter(m, ajuste), 'rb') as f: b = f.read()
    p = b.split(b'\xff\xd9\xff\xd8')
    return [(b'\xff\xd8' if i else b'') + x + (b'\xff\xd9' if i < len(p) - 1 else b'') for i, x in enumerate(p)]
def importar(nome, origem, mover=False):
    ext = os.path.splitext(nome)[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png', '.bmp', '.webp', '.gif', '.mp4', '.mov', '.webm', '.mkv', '.avi'): raise ValueError('use foto, GIF ou vídeo')
    m = uuid.uuid4().hex[:12]; d = pasta(m); os.makedirs(d)
    try:
        (shutil.move if mover else shutil.copyfile)(origem, os.path.join(d, 'original' + ext))
        info = dict(id=m, nome=os.path.splitext(os.path.basename(nome))[0][:60], arquivo='original' + ext, criado=time.time())
        gravar = lambda: json.dump(info, open(os.path.join(d, 'meta.json'), 'w', encoding='utf8'), ensure_ascii=False)
        gravar(); q = quadros(m, 'preencher'); capa = Image.open(io.BytesIO(q[len(q) // 3])).convert('RGB')
        capa.resize((200, 200), Image.LANCZOS).save(os.path.join(d, 'capa.jpg'), quality=85)
        a = np.asarray(capa.resize((24, 24))).reshape(-1, 3).astype(np.float32); peso = (a.max(1) - a.min(1)) ** 2 + 1
        c = vivas((a * peso[:, None]).sum(0) / peso.sum()); c = c / c.max() * 255
        info.update(quadros=len(q), cor='#%02x%02x%02x' % tuple(int(x) for x in c)); gravar()
    except BaseException: shutil.rmtree(d, ignore_errors=True); raise
    return info
def lista():
    r = [x for x in (meta(m) for m in os.listdir(MIDIA)) if x and 'cor' in x]
    return sorted(r, key=lambda x: -x['criado'])

# ---------------------------------------------------------------- tela
def laco_tela():
    global cores_tela
    t = None; chave = None; qs = []; pronto = {}; espera = 0
    while not parar.is_set():
        try:
            with trava: c = dict(cfg['tela']); ligado = cfg['ligado']
            if chave is None or chave[0] != (c['midia'], c['ajuste']):
                try: qs = quadros(c['midia'], c['ajuste']) if c['midia'] and meta(c['midia']) else []
                except (ValueError, OSError) as e: log('midia', e); qs = []
                chave = ((c['midia'], c['ajuste']), None); inicio = time.time()
            if t is None and time.time() > espera:
                try: t = pecas.Tela(); estado['tela'] = 'ok'; log('tela', t.info.get('model'), t.info.get('version'))
                except OSError:
                    espera = time.time() + 4
                    estado['tela'] = 'R5ync aberto' if 'r5ync.exe' in pecas.abertos() else 'desconectada'
            base = {90: 90, 270: 90, 180: 180}.get(t.info.get('angle', 0), 0) if t else 0
            aj = (base, c['giro'], c['brilho'], ligado)
            if chave[1] != aj: chave = (chave[0], aj); pronto = {}
            agora = time.time(); i = int((agora - inicio) * FPS) % len(qs) if len(qs) > 1 else 0
            if i not in pronto:
                im = Image.open(io.BytesIO(qs[i])).convert('RGB') if qs and ligado else Image.new('RGB', (LADO, LADO))
                z = vivas(np.asarray(im.resize((8, 8), Image.BOX)).mean(0))
                if c['brilho'] < 100: im = ImageEnhance.Brightness(im).enhance(c['brilho'] / 100)
                g = (base - c['giro']) % 360
                if g: im = im.transpose({90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}[g])
                for ql in (88, 78, 65, 50, 35):
                    im.save(b := io.BytesIO(), 'JPEG', quality=ql)
                    if b.tell() < 80000: break
                pronto[i] = (b.getvalue(), z)
            jpg, z = pronto[i]; cores_tela = z; quadro_atual[0] = qs[i] if qs else None
            if t: t.quadro(jpg)
            if len(qs) > 1 and ligado: time.sleep(max(.002, inicio + (int((agora - inicio) * FPS) + 1) / FPS + .001 - time.time()))  # acorda no quadro seguinte
            else: parar.wait(.1)
        except OSError as e:
            log('tela caiu:', e); estado['tela'] = 'desconectada'
            if t: t.close()
            t = None; espera = time.time() + 3
        except Exception: log(traceback.format_exc()); parar.wait(2)
    if t: t.close()

# ---------------------------------------------------------------- luzes
vivo = np.zeros((9, 20, 3), np.uint8)  # as cores de agora, para a janela desenhar
MOSTRA = np.linspace(0, 1, 20)
def laco_luzes():
    nol = None; espera = cheio = conf = 0; suave = np.zeros((8, 126, 3), np.float32); briga = False; fase = np.zeros(8); antes = time.time()
    while not parar.is_set():
        ini = time.time()
        try:
            if ini - conf > 6:
                conf = ini; b = 'nolliergb.exe' in pecas.abertos()
                if b != briga: briga = b; log('NollieRGB aberto' if b else 'NollieRGB fechado')
                if b: estado['luzes'] = 'NollieRGB aberto'
                elif nol: estado['luzes'] = 'ok'
            if nol is None and ini > espera and not briga:
                try: nol = pecas.Nollie(); estado['luzes'] = 'ok'; cheio = 0; log('controladora ok')
                except OSError: estado['luzes'] = 'desconectada'; espera = ini + 4
            if nol is None or briga: parar.wait(.5); continue
            with trava: ls = copy.deepcopy(cfg['luzes'][:8]); ligado = cfg['ligado']; cont = cfg['continuo']
            alvo = np.zeros((8, 126, 3), np.float32); passo = min(ini - antes, .2); antes = ini
            juntas = len({(l['efeito'], l['vel']) for l in ls}) == 1
            for i, l in enumerate(ls): fase[i] += passo * efeitos.ritmo(l['vel'])
            if juntas: fase[:] = fase[0]
            de, ate = min(l['lugar'][0] for l in ls), max(l['lugar'][0] + l['lugar'][2] for l in ls)
            for i, l in enumerate(ls):
                p = l['lugar']; trecho = ((p[0] - de) / (ate - de), (p[0] + p[2] - de) / (ate - de)) if cont else (0, 1)
                if ligado: alvo[i, :l['leds']] = efeitos.pintar(l, fase[i], cores_tela, None, trecho)
                if identificar[0] == i and ini < identificar[1] and identificar[2]:
                    alvo[i] = 0; alvo[i, :l['leds']] = 45; alvo[i, l['leds'] - 1] = (255, 0, 0)  # regua: a ultima luz em vermelho
                elif identificar[0] == i and ini < identificar[1]: alvo[i, :l['leds']] = 200 if int(ini * 4) % 2 else 0
                elif identificar[0] is not None and ini < identificar[1]: alvo[i] = 0
            for i, ps in list(prova.items()) if ini >= identificar[1] else ():  # padrao de contagem: pedacos [inicio, fim, cor] em cada saida
                alvo[i] = 0
                for a, b, c in ps: alvo[i, a:b] = rgb(c)
            suave += (alvo - suave) * .45
            for i, l in enumerate(ls): vivo[i] = np.clip(suave[i, (MOSTRA * (l['leds'] - 1)).astype(int)], 0, 255)
            tudo = ini - cheio > 1
            if tudo: cheio = ini
            nol.enviar(list(np.clip(suave + .5, 0, 255).astype(np.uint8)), tudo)
            mexe = np.abs(alvo - suave).max() > 1 or ini < identificar[1] or (ligado and any(l['efeito'] not in ('fixa', 'apagado') for l in ls))
            parar.wait(max(.003, (.033 if mexe else .1) - (time.time() - ini)))
        except OSError as e:
            log('controladora caiu:', e); estado['luzes'] = 'desconectada'
            if nol: nol.close()
            nol = None; espera = time.time() + 3
        except Exception: log(traceback.format_exc()); parar.wait(2)
    if nol: nol.close()
def laco_asus():
    feito = None; pedido = None; quando = visto = 0; falhas = 0
    while not parar.wait(.2):
        with trava: l = dict(cfg['luzes'][8]); lig = cfg['ligado']; m = cfg['tela']['midia']; ac = copy.deepcopy(cfg['acerto'])
        e, c = l['efeito'], rgb(l['cor'])
        if e == 'tela': c = rgb((meta(m) or {}).get('cor', l['cor'])) if m else c
        jeito = efeitos.LISTA[e][3]
        if jeito and jeito[0] == '#': c = rgb(jeito)
        if e != 'apagado': e = jeito if jeito in ('respirar', 'arco') else 'fixa'
        if not lig or e == 'apagado': c = (0, 0, 0); e = 'fixa'
        f = l['brilho'] / 100; q = (e if e in ('respirar', 'arco') else 'fixa', tuple((p, pecas.acertar([x * f for x in c], ac[p], ac[p + '_claro']) if e != 'arco' else (min(255, 255 * f * ac[p]['brilho'] / 100), 0, 0)) for p in pecas.PARTES), l['vel'])
        t = time.time(); z = t * efeitos.ritmo(l['vel'])
        vivo[8] = np.clip(efeitos.pintar(dict(efeito='ciclo' if q[0] == 'arco' else q[0], cor='#%02x%02x%02x' % tuple(c), cor2='#000000', brilho=l['brilho'], inverter=False), z, cores_tela, 20), 0, 255)
        if q != pedido: pedido = q; quando = t; falhas = 0
        if feito is not None and t - visto > 8:
            visto = t
            if not pecas.asus_nosso(): log('a ASUS trocou o efeito; aplicando o nosso de novo'); feito = None; quando = t + 2
        if q == feito or t - quando < .5 or falhas > 3: continue
        try: pecas.asus_enviar(pecas.asus_roteiro(q[0], dict(q[1]), q[2] / 100)); feito = q; visto = time.time(); estado['asus'] = 'ok'; falhas = 0
        except (OSError, subprocess.SubprocessError) as x: falhas += 1; quando = time.time() + 5 * falhas; estado['asus'] = 'sem resposta'; log('asus:', x)

# ---------------------------------------------------------------- inicio com o Windows
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
PYW = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
def inicia():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as c: winreg.QueryValueEx(c, 'PainelPC'); return True
    except OSError: return False
def por_inicio(v):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE) as c:
        if v: winreg.SetValueEx(c, 'PainelPC', 0, winreg.REG_SZ, f'"{PYW}" "{os.path.join(AQUI, "painel.py")}" --inicio')
        else:
            try: winreg.DeleteValue(c, 'PainelPC')
            except FileNotFoundError: pass

# ---------------------------------------------------------------- perfis
def foto(): return copy.deepcopy(dict(luzes=cfg['luzes'], tela=cfg['tela']))
def aplicar(nome=None):
    """sem nome: volta para o que foi guardado no botao Salvar"""
    with trava:
        p = cfg['salvo'] if nome is None else cfg['perfis'][nome]
        if not p: raise ValueError('você ainda não salvou nada')
        for a, b in zip(cfg['luzes'], p['luzes']): mudar_luz(a, {x: y for x, y in b.items() if x not in ('nome', 'leds', 'inverter', 'lugar')})
        mudar_tela(p['tela']); cfg['ligado'] = True; sujo[0] = 1

R5 = os.path.join(os.environ.get('APPDATA', ''), 'R5ync', 'media')
def trazer_r5():
    tem = {x['nome'] for x in lista()}; arqs = [os.path.join(d, f) for s in ('image', 'video') for d, _, fs in os.walk(os.path.join(R5, s)) for f in fs]
    arqs = [a for a in arqs if os.path.splitext(os.path.basename(a))[0][:60] not in tem]; estado['importando'] = len(arqs)
    for a in arqs:
        try: importar(os.path.basename(a), a)
        except Exception as e: log('r5ync', os.path.basename(a), e)
        estado['importando'] -= 1
    estado['importando'] = 0

# ---------------------------------------------------------------- janela
class Web(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def ok_host(s): return s.headers.get('Host') in (f'127.0.0.1:{PORTA}', f'localhost:{PORTA}')
    def responder(s, corpo, tipo='application/json', cod=200, cache='no-store'):
        if not isinstance(corpo, bytes): corpo = json.dumps(corpo, ensure_ascii=False).encode()
        s.send_response(cod); s.send_header('Content-Type', tipo); s.send_header('Content-Length', str(len(corpo))); s.send_header('Cache-Control', cache); s.end_headers(); s.wfile.write(corpo)
    def fluxo(s, tipo):
        s.close_connection = True; s.send_response(200); s.send_header('Content-Type', tipo); s.send_header('Cache-Control', 'no-store'); s.send_header('Connection', 'close'); s.end_headers()
    def video(s):
        """a mesma imagem que vai para a tela, quadro a quadro, sem converter de novo"""
        s.fluxo('multipart/x-mixed-replace; boundary=q'); s.wfile.write(b'--q\r\n'); ultimo = None; quando = 0
        try:
            while not parar.is_set():
                q = quadro_atual[0]
                if q is not None and (q is not ultimo or time.time() - quando > 2):
                    s.wfile.write(b'Content-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n' % len(q) + q + b'\r\n--q\r\n'); ultimo = q; quando = time.time()
                time.sleep(.012)
        except OSError: pass
    def vivo(s):
        s.fluxo('text/event-stream')
        try:
            while not parar.is_set():
                s.wfile.write(b'data: ' + (vivo.tobytes() + np.clip(cores_tela, 0, 255).astype(np.uint8).tobytes()).hex().encode() + b'\n\n'); time.sleep(.05)
        except OSError: pass
    def do_GET(s):
        if not s.ok_host(): return s.responder({'erro': 'negado'}, cod=403)
        u = s.path.split('?')[0]
        try:
            if u == '/': return s.responder(open(os.path.join(AQUI, 'web', 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
            if u in ('/icone.png', '/favicon.ico'): return s.responder(open(os.path.join(AQUI, 'web', 'trilume.png'), 'rb').read(), 'image/png')
            if u == '/api/estado':
                with trava: c = copy.deepcopy(cfg)
                visuais = [p for p in c['perfis'].values()]; c['perfis'] = [dict(nome=n, midia=p['tela']['midia'], cor=p['luzes'][0]['cor']) for n, p in c['perfis'].items()]
                return s.responder(dict(cfg=c, pecas=estado, midias=lista(), inicio=inicia(), visuais=visuais, r5=os.path.isdir(R5), efeitos=[dict(id=k, nome=v[0], grupo=v[1], cores=v[2], asus=bool(v[3])) for k, v in efeitos.LISTA.items()], padrao=efeitos.VISIVEIS, versao=os.path.getmtime(os.path.join(AQUI, 'web', 'index.html'))))
            if u == '/api/video': return s.video()
            if u == '/api/vivo': return s.vivo()
            if u == '/api/amostras':
                q = urllib.parse.parse_qs(s.path.partition('?')[2]); a = efeitos.amostras(cor_ok('#' + q['a'][0]), cor_ok('#' + q['b'][0]), cores_tela)
                Image.fromarray(a).save(b := io.BytesIO(), 'PNG', compress_level=1); return s.responder(b.getvalue(), 'image/png')
            if u.startswith('/api/capa/'): return s.responder(open(os.path.join(pasta(u[10:]), 'capa.jpg'), 'rb').read(), 'image/jpeg', cache='max-age=86400')
        except (OSError, ValueError, KeyError): pass
        s.responder({'erro': 'não achei'}, cod=404)
    def do_POST(s):
        n = int(s.headers.get('Content-Length') or 0)
        if not s.ok_host() or s.headers.get('X-Painel') != '1' or n > 600_000_000: s.close_connection = True; return s.responder({'erro': 'negado'}, cod=403)
        u, _, q = s.path.partition('?')
        try:
            if u == '/api/midia':
                tmp = os.path.join(DADOS, uuid.uuid4().hex + '.envio')
                with open(tmp, 'wb') as f:
                    while n > 0:
                        b = s.rfile.read(min(n, 1 << 20))
                        if not b: raise ValueError('o envio parou no meio')
                        f.write(b); n -= len(b)
                try: i = importar(urllib.parse.parse_qs(q)['nome'][0], tmp, True)
                finally:
                    if os.path.exists(tmp): os.remove(tmp)
                with trava: cfg['tela']['midia'] = i['id']; sujo[0] = 1
                return s.responder(i)
            d = json.loads(s.rfile.read(n) or b'{}')
            with trava:
                if u == '/api/luz':
                    for i in d['alvos']: mudar_luz(cfg['luzes'][num(i, 0, 8)], d['muda'])
                elif u == '/api/acerto': mudar_acerto(cfg['acerto'][d['parte']], d['muda'])
                elif u == '/api/tela': mudar_tela(d)
                elif u == '/api/continuo': cfg['continuo'] = bool(d['v'])
                elif u == '/api/mapa':
                    for i, p in d.items(): mudar_luz(cfg['luzes'][num(i, 0, 8)], {'lugar': p})
                elif u == '/api/ligado': cfg['ligado'] = bool(d['v'])
                elif u == '/api/identificar': identificar[:] = [num(d['i'], 0, 7), time.time() + (0 if d.get('fim') else 60 if d.get('regua') else 3), bool(d.get('regua'))]
                elif u == '/api/efeitos': cfg['efeitos'] = [e for e in efeitos.LISTA if e in d['v']]
                elif u == '/api/prova': novo = {num(i, 0, 7): [(num(a, 0, 126), num(b, 0, 126), cor_ok(c)) for a, b, c in ps] for i, ps in d.items()}; prova.clear(); prova.update(novo)
                elif u == '/api/salvar': cfg['salvo'] = foto()
                elif u == '/api/salvo/usar': aplicar()
                elif u == '/api/perfil/salvar':
                    nome = str(d['nome']).strip()[:30]
                    if not nome: raise ValueError('dê um nome ao perfil')
                    cfg['perfis'][nome] = foto()
                elif u == '/api/perfil/usar': aplicar(d['nome'])
                elif u == '/api/perfil/apagar': cfg['perfis'].pop(d['nome'], None)
                elif u == '/api/midia/apagar':
                    p = pasta(d['id'])
                    if cfg['tela']['midia'] == d['id']: cfg['tela']['midia'] = None
                    shutil.rmtree(p)
                elif u == '/api/inicio': por_inicio(d['v'])
                elif u == '/api/r5ync':
                    if not estado['importando']: threading.Thread(target=trazer_r5, daemon=True).start()
                elif u == '/api/abrir': abrir()
                elif u == '/api/sair': threading.Timer(.3, encerrar).start()
                else: return s.responder({'erro': 'não achei'}, cod=404)
                sujo[0] = 1
            s.responder({'ok': True})
        except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
            log(u, repr(e)); s.close_connection = True; s.responder({'erro': str(e) if isinstance(e, ValueError) else 'não deu certo'}, cod=400)

def vestir():
    try: janela.vestir(os.path.join(AQUI, 'web', 'trilume.ico'), f'"{PYW}" "{os.path.join(AQUI, "painel.py")}"')
    except Exception as e: log('icone da janela', repr(e))
def abrir():
    edge = next((p for p in (os.path.join(os.environ.get(v, ''), 'Microsoft', 'Edge', 'Application', 'msedge.exe') for v in ('ProgramFiles(x86)', 'ProgramFiles')) if os.path.exists(p)), None)
    url = f'http://127.0.0.1:{PORTA}/'
    if edge:
        subprocess.Popen([edge, '--app=' + url, '--window-size=1180,800', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--inprivate', '--user-data-dir=' + os.path.join(DADOS, 'janela')])
        threading.Thread(target=vestir, daemon=True).start()
    else: os.startfile(url)
bandeja = None
def encerrar():
    parar.set()
    if bandeja: bandeja.fechar()

def principal():
    global bandeja
    class Srv(ThreadingHTTPServer): allow_reuse_address = False; daemon_threads = True
    try: srv = Srv(('127.0.0.1', PORTA), Web)
    except OSError:
        # ja esta aberto: pede para ele mostrar a janela
        import urllib.request
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{PORTA}/api/abrir', b'{}', {'X-Painel': '1'}), timeout=5); return
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
    log('abriu'); fios = [threading.Thread(target=f, daemon=True) for f in (srv.serve_forever, laco_tela, laco_luzes, laco_asus)]
    for f in fios: f.start()
    def gravador():
        while not parar.wait(1.5):
            if sujo[0]:
                try: salvar()
                except OSError as e: log('salvar', e)
    threading.Thread(target=gravador, daemon=True).start()
    try: janela.menu_iniciar(os.path.join(AQUI, 'web', 'trilume.ico'), PYW, f'"{os.path.join(AQUI, "painel.py")}"', AQUI)
    except Exception as e: log('menu iniciar', repr(e))
    if '--inicio' not in sys.argv and '--sem-janela' not in sys.argv: abrir()
    else: threading.Thread(target=vestir, daemon=True).start()  # janela que ficou aberta de antes
    from bandeja import Bandeja
    def menu():
        with trava: return [('Abrir Trilume', abrir), None] + ([('Meu visual', aplicar)] if cfg['salvo'] else []) + [(n, lambda n=n: aplicar(n)) for n in cfg['perfis']] + ([None] if cfg['perfis'] or cfg['salvo'] else []) + \
            [('Apagar tudo' if cfg['ligado'] else 'Acender tudo', alternar), None, ('Sair', encerrar)]
    def alternar():
        with trava: cfg['ligado'] = not cfg['ligado']; sujo[0] = 1
    bandeja = Bandeja('Trilume', os.path.join(AQUI, 'web', 'trilume.ico'), abrir, menu)
    bandeja.rodar(); parar.set()
    for f in fios[1:]: f.join(4)
    salvar(); log('fechou')

if __name__ == '__main__':
    try: principal()
    except Exception: log(traceback.format_exc()); raise
