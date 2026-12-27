"""A janela e desenhada pelo Edge: aqui ela ganha o icone e a identidade do Trilume na barra de tarefas."""
import ctypes as C, ctypes.wintypes as W, os, time, uuid
u = C.WinDLL('user32'); sh = C.WinDLL('shell32'); ole = C.WinDLL('ole32')
APP = 'icadux.Trilume'
ACHAR = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u.EnumWindows.argtypes = [ACHAR, W.LPARAM]; u.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, C.c_int]; u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
u.IsWindowVisible.argtypes = [W.HWND]; u.LoadImageW.argtypes = [W.HINSTANCE, W.LPCWSTR, W.UINT, C.c_int, C.c_int, W.UINT]; u.LoadImageW.restype = W.HANDLE
u.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM, W.UINT, W.UINT, C.POINTER(C.c_size_t)]

class GUID(C.Structure): _fields_ = [('b', C.c_ubyte * 16)]
def guid(t): return GUID((C.c_ubyte * 16)(*uuid.UUID(t).bytes_le))
class CHAVE(C.Structure): _fields_ = [('g', GUID), ('pid', W.DWORD)]
class VALOR(C.Structure): _fields_ = [('vt', W.WORD), ('r', W.WORD * 3), ('s', C.c_wchar_p), ('x', C.c_void_p)]
u.SetPropW.argtypes = [W.HWND, W.LPCWSTR, W.HANDLE]; u.RemovePropW.argtypes = [W.HWND, W.LPCWSTR]; u.NotifyWinEvent.argtypes = [W.DWORD, W.HWND, W.LONG, W.LONG]
sh.SHGetPropertyStoreForWindow.argtypes = [W.HWND, C.POINTER(GUID), C.POINTER(C.c_void_p)]; sh.SHGetPropertyStoreForWindow.restype = C.HRESULT

def janelas():
    r = []
    def ver(h, _):
        t, c = C.create_unicode_buffer(200), C.create_unicode_buffer(60)
        if u.IsWindowVisible(h):
            u.GetWindowTextW(h, t, 200); u.GetClassNameW(h, c, 60)
            if c.value.startswith('Chrome_WidgetWin') and t.value.startswith('Trilume') and 'Microsoft' not in t.value: r.append(h)
        return True
    u.EnumWindows(ACHAR(ver), 0); return r

def _met(p, i, *tipos):
    v = C.cast(C.cast(p, C.POINTER(C.c_void_p))[0], C.POINTER(C.c_void_p)); f = C.WINFUNCTYPE(C.HRESULT, C.c_void_p, *tipos)(v[i])
    return lambda *a: f(p, *a)
def _soltar(p): C.WINFUNCTYPE(C.c_ulong, C.c_void_p)(C.cast(C.cast(p, C.POINTER(C.c_void_p))[0], C.POINTER(C.c_void_p))[2])(p)
ole.CoCreateInstance.argtypes = [C.POINTER(GUID), C.c_void_p, W.DWORD, C.POINTER(GUID), C.POINTER(C.c_void_p)]; ole.CoCreateInstance.restype = C.HRESULT

def menu_iniciar(ico, programa, argumentos, pasta):
    """atalho no menu Iniciar com a mesma identidade da janela: e dele que as barras tiram o nome e o icone"""
    alvo = os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Trilume.lnk')
    if os.path.exists(alvo): return
    ole.CoInitializeEx(None, 0); l, s, f = C.c_void_p(), C.c_void_p(), C.c_void_p()
    ole.CoCreateInstance(C.byref(guid('00021401-0000-0000-c000-000000000046')), None, 1, C.byref(guid('000214f9-0000-0000-c000-000000000046')), C.byref(l))
    try:
        for i, x in ((20, programa), (11, argumentos), (9, pasta), (7, 'Luzes e tela do PC num lugar só')): _met(l, i, C.c_wchar_p)(x)
        _met(l, 17, C.c_wchar_p, C.c_int)(ico, 0); qi = _met(l, 0, C.POINTER(GUID), C.POINTER(C.c_void_p))
        qi(C.byref(guid('886d8eeb-8cf2-4446-8d02-cdba1dbdcf99')), C.byref(s)); qi(C.byref(guid('0000010b-0000-0000-c000-000000000046')), C.byref(f))
        _met(s, 6, C.POINTER(CHAVE), C.POINTER(VALOR))(C.byref(CHAVE(guid('9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3'), 5)), C.byref(VALOR(31, (W.WORD * 3)(), APP, None)))
        _met(s, 7)(); _met(f, 6, C.c_wchar_p, W.BOOL)(alvo, True)
    finally:
        for p in (f, s, l):
            if p: _soltar(p)

def reler(h):
    """tira a janela da barra e devolve, sem sumir da tela: quem ja tinha guardado a identidade do Edge le de novo"""
    u.SetPropW(h, 'ITaskList_Deleted', 1); u.NotifyWinEvent(0x000B, h, 0, 0); time.sleep(.6); u.RemovePropW(h, 'ITaskList_Deleted'); u.NotifyWinEvent(0x000B, h, 0, 0)

def identidade(h, ico, comando):
    p = C.c_void_p(); sh.SHGetPropertyStoreForWindow(h, C.byref(guid('886d8eeb-8cf2-4446-8d02-cdba1dbdcf99')), C.byref(p))
    por = _met(p, 6, C.POINTER(CHAVE), C.POINTER(VALOR))
    try:
        # 2 = comando, 4 = nome, 3 = icone, 5 = identidade (por ultimo)
        for pid, s in ((2, comando), (4, 'Trilume'), (3, ico + ',0'), (5, APP)):
            por(C.byref(CHAVE(guid('9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3'), pid)), C.byref(VALOR(31, (W.WORD * 3)(), s, None)))
        _met(p, 7)()
    finally: _soltar(p)

icones = {}
def vestir(ico, comando, segundos=20):
    """o Edge repoe o icone dele enquanto a pagina carrega, entao insiste por alguns segundos"""
    ole.CoInitializeEx(None, 0); feitas = set(); fim = time.time() + segundos
    for tipo, lado in ((1, 48), (0, 24)):
        if tipo not in icones: icones[tipo] = u.LoadImageW(None, ico, 1, lado, lado, 0x10)
    while time.time() < fim:
        for h in janelas():
            if h not in feitas: identidade(h, ico, comando); reler(h); feitas.add(h)
            for tipo, i in icones.items(): u.SendMessageTimeoutW(h, 0x80, tipo, i, 2, 500, C.byref(C.c_size_t()))
        time.sleep(.5)
