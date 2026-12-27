"""Fala com as tres pecas: Nollie8 (USB HID), tela do water cooler (serial) e servico de luz da ASUS.
So usa comandos de uso diario. Nada de firmware, numero de serie ou reinicio."""
import ctypes as C, ctypes.wintypes as W, json, os, shutil, subprocess, time, winreg
AQUI = os.path.dirname(os.path.abspath(__file__))
SEM_JANELA = 0x08000000
k = C.WinDLL('kernel32', use_last_error=True)
k.CreateFileW.restype = W.HANDLE
k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
for f in ('WriteFile', 'ReadFile'):
    getattr(k, f).argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p]
for f in ('SetCommState', 'SetCommTimeouts'):
    getattr(k, f).argtypes = [W.HANDLE, C.c_void_p]
k.CloseHandle.argtypes = [W.HANDLE]
k.CreateToolhelp32Snapshot.restype = W.HANDLE
k.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]

class PROC(C.Structure):
    _fields_ = [('dwSize', W.DWORD), ('u', W.DWORD), ('pid', W.DWORD), ('heap', C.c_size_t), ('mod', W.DWORD),
                ('thr', W.DWORD), ('pai', W.DWORD), ('pri', W.LONG), ('fl', W.DWORD), ('nome', W.WCHAR * 260)]
for f in ('Process32FirstW', 'Process32NextW'):
    getattr(k, f).argtypes = [W.HANDLE, C.POINTER(PROC)]

def abertos():
    h = k.CreateToolhelp32Snapshot(2, 0); p = PROC(); p.dwSize = C.sizeof(PROC); nomes = set()
    ok = k.Process32FirstW(h, C.byref(p))
    while ok:
        nomes.add(p.nome.lower()); ok = k.Process32NextW(h, C.byref(p))
    k.CloseHandle(h)
    return nomes

class Porta:
    def __init__(s, caminho, share=0):
        s.h = k.CreateFileW(caminho, 0xC0000000, share, None, 3, 0, None)
        if s.h in (None, C.c_void_p(-1).value): raise C.WinError(C.get_last_error())
    def write(s, b):
        n = W.DWORD()
        if not k.WriteFile(s.h, b, len(b), C.byref(n), None): raise C.WinError(C.get_last_error())
        if n.value != len(b): raise OSError('envio incompleto')
    def read(s, m=4096):
        b = C.create_string_buffer(m); n = W.DWORD()
        if not k.ReadFile(s.h, b, m, C.byref(n), None): raise C.WinError(C.get_last_error())
        return b.raw[:n.value]
    def close(s):
        if s.h: k.CloseHandle(s.h); s.h = None

def instancias(caminho):
    base = 'SYSTEM\\CurrentControlSet\\Enum\\' + caminho
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as c:
            return [winreg.EnumKey(c, i) for i in range(winreg.QueryInfoKey(c)[0])]
    except OSError: return []

class Nollie:
    SAIDAS, MAX = 8, 126
    def __init__(s):
        s.p, erro = None, OSError('controladora desconectada')
        for i in instancias('HID\\VID_16D5&PID_2A08&MI_02'):
            try: s.p = Porta('\\\\?\\HID#VID_16D5&PID_2A08&MI_02#' + i + '#{4d1e55b2-f16f-11cf-88cb-001111000030}', 3); break
            except OSError as e: erro = e
        if not s.p: raise erro
        s.antes = {}
    def enviar(s, cores, tudo=False):
        """cores: lista de 8 arrays uint8 (126, 3) em RGB"""
        mudou = False
        for ch, a in enumerate(cores):
            b = a[:, [1, 0, 2]].tobytes()
            for p in range(6):
                q = b[p * 63:p * 63 + 63]
                if tudo or s.antes.get((ch, p)) != q:
                    s.p.write(bytes((0, p + ch * 6)) + q); s.antes[(ch, p)] = q; mudou = True
        if mudou: s.p.write(b'\0\xff' + bytes(63))
    def close(s): s.p.close()

class Tela:
    def __init__(s):
        s.p, erro = None, OSError('tela desconectada')
        for i in instancias('USB\\VID_33C3&PID_7791'):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 'SYSTEM\\CurrentControlSet\\Enum\\USB\\VID_33C3&PID_7791\\' + i + '\\Device Parameters') as c:
                    s.p = Porta('\\\\.\\' + winreg.QueryValueEx(c, 'PortName')[0]); break
            except OSError as e: erro = e
        if not s.p: raise erro
        try:
            dcb = C.create_string_buffer(28); dcb[0] = 28
            if not (k.BuildCommDCBW('baud=2000000 parity=N data=8 stop=1 dtr=on rts=on', dcb) and k.SetCommState(s.p.h, dcb)
                    and k.SetCommTimeouts(s.p.h, (W.DWORD * 5)(50, 0, 200, 0, 3000))): raise C.WinError(C.get_last_error())
            s.info = s._info(); s.vivo = 0
        except BaseException: s.p.close(); raise
    def _cmd(s, tecla, dados=b''):
        b = b'\x55\xaa' + (len(dados) + 7).to_bytes(2, 'little') + bytes([tecla]) + dados
        s.p.write(b + (sum(b) & 0xFFFF).to_bytes(2, 'little'))
    def _info(s):
        for _ in range(3):
            s._cmd(6); b = b''; t = time.time()
            while time.time() - t < 1.5:
                b += s.p.read(); a, z = b.find(b'{'), b.rfind(b'}')
                if a >= 0 and z > a:
                    try: return json.loads(b[a:z + 1])['data']
                    except ValueError: pass
        raise OSError('a tela não respondeu')
    def quadro(s, jpg):
        t = time.time()
        if t - s.vivo > 1.5: s._cmd(17); s.vivo = t
        s.p.write(jpg)
    def close(s): s.p.close()

# ---------------------------------------------------------------- ASUS
ROTEIRO = 'C:\\Program Files (x86)\\LightingService\\script\\LastScript.xml'
MODELO = os.path.join(AQUI, 'modelo-asus.xml')

def _onda(tipo, slot, mx, mn, freq):
    return (f'<wave><type>{tipo}</type><max>{mx}</max><min>{mn}</min><length>23</length><tile>0</tile><freq>{freq}</freq><phase>0</phase>'
            f'<balance>0</balance><start>0</start><velocity>0</velocity><isCycle>0</isCycle><bindToSlot><slot key="{slot}"/></bindToSlot><customized/></wave>')

PARTES = ('placa', 'memoria', 'fita')
def acertar(rgb, a, claro=None):
    """compensa o LED de cada parte: tira a mistura (pureza), pesa vermelho/verde/azul e o brilho, sem mudar o tom ao passar do limite"""
    m = max(rgb)
    if not m: return (0.0, 0.0, 0.0)
    if claro: s = 1 - min(rgb) / m; a = {k: claro[k] * (1 - s) + a[k] * s for k in a}  # branco e tons claros tem o proprio acerto
    c = [(x / m) ** (1 + a['pureza'] / 50) * m * a[k] / 100 * a['brilho'] / 100 for x, k in zip(rgb, 'rgb')]
    return tuple(round(x * min(1, 255 / max(max(c), 1)), 2) for x in c)

def _parte(tipo): return 'memoria' if tipo == 'DIMM' else 'fita' if tipo == 'AddressableStrip' else 'placa'

def asus_roteiro(efeito, cores, vel):
    """cores: uma cor (r, g, b) para cada parte de PARTES"""
    import colorsys, re
    def item(n, rgb):
        h, l, sat = colorsys.rgb_to_hls(*[x / 255 for x in rgb]); ondas = _onda('ConstantWave', 'ALPHA', 1, 0, 0)
        if efeito == 'respirar': ondas += _onda('SineWave', 'LIGHTNESS', round(l, 4), 0, round(.08 + .5 * vel, 3))
        if efeito == 'arco': ondas += _onda('SawtoothWave', 'HUE', 1, 0, round(.03 + .4 * vel, 3)); sat = 1
        return (f'<effect key="{n}"><viewportTransform><rotate><x>0</x><y>0</y><angle>0</angle></rotate><balance>0</balance><method key="point"/></viewportTransform>'
                f'<waveList>{ondas}</waveList><initColor><hue>{h:.6f}</hue><saturation>{sat:.6f}</saturation><lightness>{l:.6f}</lightness><alpha>1</alpha></initColor></effect>')
    if not os.path.exists(MODELO): shutil.copyfile(ROTEIRO, MODELO)  # primeira vez: a lista de pecas vem do ultimo efeito aplicado neste PC
    with open(MODELO, encoding='utf8') as f: x = f.read()
    vp = re.search(r'<viewport>\s*<group.*?</viewport>\s*(?=<effectList>)', x, re.S)
    if not vp: raise OSError('modelo-asus.xml sem a lista de peças')
    vp = vp[0].replace('MusicStatic_SingleEff', 'Painel'); outros = iter(range(1000, 9999))
    vp = re.sub(r'<group key="(?!Painel)[^"]*"', lambda _: f'<group key="Painel{next(outros)}"', vp)
    grupos = [(n, _parte(re.search(r'<type>([^<]+)', g)[1])) for n, g in re.findall(r'<group key="([^"]+)"(.*?)</group>', vp, re.S)]; nomes = [n for n, _ in grupos]
    fila = ''.join(f'<effect key="{n}"><viewport>{n}</viewport><trigger>OneTime</trigger><delay>0</delay><duration>-1</duration><layer>0</layer></effect>' for n in nomes)
    lista = ''.join(item(n, cores[p]) for n, p in grupos)
    return ('<root><header>AURA_3.0</header><performance>0</performance><performanceLevel>0</performanceLevel><version>1.0</version>'
            f'<effectProvider><period>2000</period><queue>{fila}</queue></effectProvider>{vp}<effectList>{lista}</effectList></root>')

def asus_enviar(xml):
    arq = os.path.join(AQUI, 'dados', 'asus.xml')
    with open(arq, 'w', encoding='utf8') as f: f.write(xml)
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(AQUI, 'asus.ps1'), arq],
                       capture_output=True, timeout=30, creationflags=SEM_JANELA)
    if b'@@ aplicado' not in r.stdout: raise OSError('o serviço de luz da ASUS não respondeu')

def asus_nosso():
    try:
        with open(ROTEIRO, encoding='utf8', errors='replace') as f: return 'key="Painel' in f.read(4000)
    except OSError: return False
