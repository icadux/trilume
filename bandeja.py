"""Icone perto do relogio, so com o que o Windows ja tem."""
import ctypes as C, ctypes.wintypes as W
u, s, k = C.WinDLL('user32', use_last_error=True), C.WinDLL('shell32'), C.WinDLL('kernel32')
PROC = C.WINFUNCTYPE(C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
class WC(C.Structure):
    _fields_ = [('style', W.UINT), ('proc', PROC), ('a', C.c_int), ('b', C.c_int), ('inst', W.HINSTANCE), ('icon', W.HANDLE), ('cur', W.HANDLE), ('bg', W.HANDLE), ('menu', W.LPCWSTR), ('nome', W.LPCWSTR)]
class NID(C.Structure):
    _fields_ = [('cbSize', W.DWORD), ('hWnd', W.HWND), ('uID', W.UINT), ('uFlags', W.UINT), ('msg', W.UINT), ('hIcon', W.HANDLE), ('tip', W.WCHAR * 128), ('st', W.DWORD), ('stm', W.DWORD),
                ('info', W.WCHAR * 256), ('ver', W.UINT), ('titulo', W.WCHAR * 64), ('fl', W.DWORD), ('guid', C.c_byte * 16), ('balao', W.HANDLE)]
def _t(f, r, *a): f.restype = r; f.argtypes = a
_t(u.DefWindowProcW, C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
_t(u.CreateWindowExW, W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HANDLE, W.HINSTANCE, C.c_void_p)
_t(u.LoadImageW, W.HANDLE, W.HINSTANCE, W.LPCWSTR, W.UINT, C.c_int, C.c_int, W.UINT)
_t(u.CreatePopupMenu, W.HANDLE); _t(u.DestroyMenu, W.BOOL, W.HANDLE)
_t(u.AppendMenuW, W.BOOL, W.HANDLE, W.UINT, C.c_size_t, W.LPCWSTR)
_t(u.TrackPopupMenu, C.c_int, W.HANDLE, W.UINT, C.c_int, C.c_int, C.c_int, W.HWND, C.c_void_p)
_t(u.PostMessageW, W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM); _t(u.SetForegroundWindow, W.BOOL, W.HWND)
_t(s.Shell_NotifyIconW, W.BOOL, W.DWORD, C.POINTER(NID)); _t(k.GetModuleHandleW, W.HINSTANCE, W.LPCWSTR)
class Bandeja:
    def __init__(z, titulo, icone, clique, menu):
        z.clique, z.menu = clique, menu; h = k.GetModuleHandleW(None); z._p = PROC(z._proc)
        z.wc = WC(proc=z._p, inst=h, nome='PainelPCBandeja'); u.RegisterClassW(C.byref(z.wc))
        z.w = u.CreateWindowExW(0, 'PainelPCBandeja', titulo, 0, 0, 0, 0, 0, None, None, h, None)
        z.novo = u.RegisterWindowMessageW('TaskbarCreated')
        z.n = NID(cbSize=C.sizeof(NID), hWnd=z.w, uID=1, uFlags=7, msg=0x8001, hIcon=u.LoadImageW(None, icone, 1, 0, 0, 0x50), tip=titulo)
        s.Shell_NotifyIconW(0, C.byref(z.n))
    def _proc(z, w, m, a, b):
        if m == 0x8001 and b & 0xFFFF == 0x0202: z.clique()
        elif m == 0x8001 and b & 0xFFFF == 0x0205:
            itens = z.menu(); h = u.CreatePopupMenu(); p = W.POINT(); u.GetCursorPos(C.byref(p))
            for i, x in enumerate(itens): u.AppendMenuW(h, 0x800 if x is None else 0, i + 1, None if x is None else x[0].replace('&', '&&'))
            u.SetForegroundWindow(w); e = u.TrackPopupMenu(h, 0x100, p.x, p.y, 0, w, None); u.DestroyMenu(h)
            if e: itens[e - 1][1]()
        elif m == getattr(z, 'novo', -1): s.Shell_NotifyIconW(0, C.byref(z.n))
        elif m == 0x10: s.Shell_NotifyIconW(2, C.byref(z.n)); u.PostQuitMessage(0); return 0
        return u.DefWindowProcW(w, m, a, b)
    def rodar(z):
        m = W.MSG()
        while u.GetMessageW(C.byref(m), None, 0, 0) > 0: u.TranslateMessage(C.byref(m)); u.DispatchMessageW(C.byref(m))
    def fechar(z): u.PostMessageW(z.w, 0x10, 0, 0)
