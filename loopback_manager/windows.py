"""Windows Network Isolation bindings. No native pointer leaves this module."""

import ctypes as ct
import subprocess
import sys
from contextlib import ExitStack
from ctypes.wintypes import BOOL, DWORD, LPCWSTR, LPWSTR, UINT
from pathlib import Path

from .i18n import tr
from .model import App, Config

Pointer = ct.c_void_p


class SidAndAttributes(ct.Structure):
    _fields_ = [("sid", Pointer), ("attributes", DWORD)]


class CountedArray(ct.Structure):
    _fields_ = [("count", DWORD), ("items", Pointer)]


class AppContainer(ct.Structure):
    _fields_ = [
        ("sid", Pointer),
        ("user_sid", Pointer),
        ("name", LPWSTR),
        ("display_name", LPWSTR),
        ("description", LPWSTR),
        ("capabilities", CountedArray),
        ("binaries", CountedArray),
        ("working_directory", LPWSTR),
        ("package", LPWSTR),
    ]


def _dll(name):
    # LOAD_LIBRARY_SEARCH_SYSTEM32
    return ct.WinDLL(name, use_last_error=True, winmode=0x800)


def _bind(function, result, *args):
    function.argtypes = args
    function.restype = result
    return function


def _check(code: int) -> None:
    if code:
        raise ct.WinError(code)


def is_admin() -> bool:
    return bool(_bind(_dll("shell32").IsUserAnAdmin, BOOL)())


def restart_as_admin() -> None:
    run = _bind(
        _dll("shell32").ShellExecuteW,
        Pointer,
        Pointer,
        LPCWSTR,
        LPCWSTR,
        LPCWSTR,
        LPCWSTR,
        ct.c_int,
    )
    # Never forward caller-supplied arguments to an elevated process.
    args = ["-I", str(Path(__file__).with_name("__main__.py").resolve())]
    result = run(None, "runas", sys.executable, subprocess.list2cmdline(args), None, 1)
    if not result or result <= 32:
        raise ct.WinError(ct.get_last_error() or result or 5)


def enable_dpi_scaling() -> None:
    # Tk 8.6 uses a single scaling factor for the process.
    _bind(_dll("user32").SetProcessDPIAware, BOOL)()


def dark_mode() -> bool:
    import winreg

    key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as settings:
            return winreg.QueryValueEx(settings, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def set_dark_caption(widget_id: int, dark: bool) -> None:
    # Tk's outer HWND owns the non-client area, including the title bar.
    hwnd = _bind(_dll("user32").GetParent, Pointer, Pointer)(widget_id)
    if hwnd:
        set_attribute = _bind(
            _dll("dwmapi").DwmSetWindowAttribute, ct.c_long, Pointer, DWORD, Pointer, DWORD
        )
        value = BOOL(dark)
        # DWMWA_USE_IMMERSIVE_DARK_MODE. Caption styling is best-effort.
        set_attribute(hwnd, 20, ct.byref(value), ct.sizeof(value))


class WindowsBackend:
    def __init__(self):
        firewall = _dll("FirewallAPI")
        kernel = _dll("kernel32")
        security = _dll("advapi32")
        apps = ct.POINTER(AppContainer)
        entries = ct.POINTER(SidAndAttributes)
        count = ct.POINTER(DWORD)
        self._enum = _bind(
            firewall.NetworkIsolationEnumAppContainers, DWORD, DWORD, count, ct.POINTER(apps)
        )
        self._free_apps = _bind(firewall.NetworkIsolationFreeAppContainers, DWORD, apps)
        self._get = _bind(
            firewall.NetworkIsolationGetAppContainerConfig, DWORD, count, ct.POINTER(entries)
        )
        self._set = _bind(firewall.NetworkIsolationSetAppContainerConfig, DWORD, DWORD, entries)
        self._to_string = _bind(security.ConvertSidToStringSidW, BOOL, Pointer, ct.POINTER(Pointer))
        self._from_string = _bind(
            security.ConvertStringSidToSidW, BOOL, LPCWSTR, ct.POINTER(Pointer)
        )
        self._load_string = _bind(
            _dll("shlwapi").SHLoadIndirectString, ct.c_long, LPCWSTR, LPWSTR, UINT, Pointer
        )
        self._local_free = _bind(kernel.LocalFree, Pointer, Pointer)
        self._heap = _bind(kernel.GetProcessHeap, Pointer)()
        self._heap_free = _bind(kernel.HeapFree, BOOL, Pointer, DWORD, Pointer)

    def _sid_text(self, sid: int) -> str:
        if not sid:
            raise ValueError(tr("empty_sid"))
        text = Pointer()
        if not self._to_string(sid, ct.byref(text)):
            raise ct.WinError(ct.get_last_error())
        try:
            return ct.wstring_at(text)
        finally:
            self._local_free(text)

    def _display_name(self, name: str, package: str) -> str:
        if name.lower().startswith("ms-resource:"):
            if not package:
                return ""
            name = f"@{{{package}?{name}}}"
        if not name.startswith("@"):
            return name
        buffer = ct.create_unicode_buffer(2048)
        if self._load_string(name, buffer, len(buffer), None) == 0:
            return buffer.value
        return ""

    def applications(self) -> list[App]:
        count = DWORD()
        items = ct.POINTER(AppContainer)()
        _check(self._enum(0, ct.byref(count), ct.byref(items)))
        try:
            apps = []
            for i in range(count.value):
                item = items[i]
                sid = self._sid_text(item.sid)
                family = item.name or item.package or ""
                name = self._display_name(item.display_name or "", item.package or "")
                apps.append(App(sid, name or family or sid, family))
            return apps
        finally:
            if items:
                _check(self._free_apps(items))

    def read(self) -> Config:
        count = DWORD()
        entries = ct.POINTER(SidAndAttributes)()
        _check(self._get(ct.byref(count), ct.byref(entries)))
        try:
            return {
                self._sid_text(entries[i].sid): entries[i].attributes for i in range(count.value)
            }
        finally:
            # GetAppContainerConfig allocates each SID and the array on the process heap.
            if entries:
                for i in range(count.value):
                    self._heap_free(self._heap, 0, entries[i].sid)
                self._heap_free(self._heap, 0, entries)

    def write(self, config: Config) -> None:
        # Pass a valid buffer even when removing the final exemption.
        entries = (SidAndAttributes * max(1, len(config)))()
        with ExitStack() as stack:
            for i, (text, attributes) in enumerate(config.items()):
                sid = Pointer()
                if not self._from_string(text, ct.byref(sid)):
                    raise ct.WinError(ct.get_last_error())
                stack.callback(self._local_free, sid)
                entries[i] = SidAndAttributes(sid, attributes)
            _check(self._set(len(config), entries))
