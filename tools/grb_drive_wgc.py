#!/usr/bin/env python3
"""
grb_drive_wgc.py - Windows.Graphics.Capture (WGC) of one window, stdlib + ctypes.

A drop-in sibling of grb_drive.py's GdiGrabber / PrintWindowGrabber / DxgiGrabber, used
by `grb_drive.py capture --method wgc` (never by `auto` until a live test has passed):

    g = WgcGrabber(hwnd)     # starts a capture session (Windows may draw a yellow border)
    f = g.grab()             # grb_drive.Frame: BGRA, top-down, the window's CLIENT area
    g.close()

Why WGC: it reads one window's own DWM surface, so unlike dxgi and bitblt it should
not care what lies on top of the window. Whether that holds for GRB, and what a
minimised window gives, is for the live test (meta/notes-harness-input.md).

Route. Every IID, vtable slot, enum value and parameter count below is taken from
the Windows SDK 10.0.26100.0 headers, and a script that reads this file's tables and the
headers re-checked them: 142 checks, all matching, and the script caught all six errors planted
in a copy to prove it can fail. Layer 2's notes page has the summary.

    RoInitialize(MTA) -> RoGetActivationFactory(GraphicsCaptureItem, IGraphicsCaptureItemInterop)
      -> CreateForWindow(hwnd, IGraphicsCaptureItem) -> Size
    D3D11CreateDevice(BGRA) -> IDXGIDevice -> CreateDirect3D11DeviceFromDXGIDevice -> IDirect3DDevice
    Direct3D11CaptureFramePool.CreateFreeThreaded(device, B8G8R8A8UIntNormalized, 2, size)
      -> CreateCaptureSession(item) -> cursor off, border off (where allowed) -> StartCapture
    grab: TryGetNextFrame (drained to the newest) -> ContentSize (Recreate on a resize)
      -> Surface -> IDirect3DDxgiInterfaceAccess -> ID3D11Texture2D
      -> CopySubresourceRegion(client box) -> staging texture -> Map -> bytes

No FrameArrived handler and no DispatcherQueue: the free-threaded pool is polled.
The client box: WGC captures the whole window, whose image is taken to start at
DWMWA_EXTENDED_FRAME_BOUNDS' top-left (inferred, checked per run in notes["origin"]),
so the client area sits at ClientToScreen(0,0) minus that corner. Coordinates must
be physical pixels: call grb_drive.set_dpi_aware() first (notes["dpi_awareness"]).

UNTESTED. Written 2026-12-03 with static checks only: no capture session has been
started with this code. Testing happens later, in a granted window, on a test window first and
GRB second. `python tools/grb_drive_wgc.py --hwnd N` is that test: it starts a capture session,
so Windows may draw a yellow border round the window while it runs.
"""
import ctypes
import os
import sys
import time
from ctypes import wintypes as wt

_HERE = os.path.dirname(os.path.abspath(__file__))     # grb_drive.py sits beside this file
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import grb_drive as gd  # noqa: E402
from grb_drive import (D3D11_BOX, D3D11_MAPPED_SUBRESOURCE, D3D11_TEXTURE2D_DESC, GUID,  # noqa: E402
                       HRESULT, Frame, release, user32, vcall)

P = ctypes.POINTER
c_void_p, c_ubyte, c_int, c_uint = ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_int, ctypes.c_uint
byref = ctypes.byref

# --------------------------------------------------------------------------- from the SDK headers
# check_headers.py reads these four tables with ast (it never imports this file) and
# compares every entry with the header it names.

IID = {
    "IGraphicsCaptureItemInterop": "3628e81b-3cac-4c60-b7f4-23ce0e0c3356",
    "IGraphicsCaptureItem": "79c3f95b-31f7-4ec2-a464-632ef5d30760",
    "IGraphicsCaptureSessionStatics": "2224a540-5974-49aa-b232-0882536f4cb5",
    "IGraphicsCaptureSession2": "2c39ae40-7d2e-5044-804e-8b6799d4cf9e",
    "IGraphicsCaptureSession3": "f2cdd966-22ae-5ea1-9596-3a289344c3be",
    "IGraphicsCaptureAccessStatics": "743ed370-06ec-5040-a58a-901f0f757095",
    "IDirect3D11CaptureFramePoolStatics2": "589b103f-6bbc-5df5-a991-02e28b3b66d5",
    "IDirect3DDevice": "a37624ab-8d5f-4650-9d3e-9eae3d9bc670",
    "IDirect3DDxgiInterfaceAccess": "a9b3d012-3df2-4ee3-b8d1-8695f457d3c1",
    "IClosable": "30d5a829-7fa4-4026-83bb-d75bae4ea99e",
    "IAsyncInfo": "00000036-0000-0000-c000-000000000046",
    "IDXGIDevice": "54ec77fa-1377-44e6-8c32-88fd5f44c84c",
    "ID3D11Texture2D": "6f15aaf2-d208-4e89-9ab4-489535d34f9c",
    "ID3D11Multithread": "9b7e4e00-342c-4106-a19f-4f2704f689f0",
}

# Vtable index of each method we call. IUnknown = 0..2; IInspectable adds GetIids,
# GetRuntimeClassName, GetTrustLevel = 3..5, so a WinRT interface's first own method is 6.
SLOT = {
    "IUnknown.QueryInterface": 0,
    "IGraphicsCaptureItemInterop.CreateForWindow": 3,
    "IGraphicsCaptureItem.get_Size": 7,
    "IGraphicsCaptureSessionStatics.IsSupported": 6,
    "IGraphicsCaptureSession.StartCapture": 6,
    "IGraphicsCaptureSession2.get_IsCursorCaptureEnabled": 6,
    "IGraphicsCaptureSession2.put_IsCursorCaptureEnabled": 7,
    "IGraphicsCaptureSession3.get_IsBorderRequired": 6,
    "IGraphicsCaptureSession3.put_IsBorderRequired": 7,
    "IGraphicsCaptureAccessStatics.RequestAccessAsync": 6,
    "IAsyncInfo.get_Status": 7,
    "IAsyncInfo.get_ErrorCode": 8,
    "IAsyncInfo.Cancel": 9,
    "IAsyncInfo.Close": 10,
    "IAsyncOperation_AppCapabilityAccessStatus.GetResults": 8,
    "IDirect3D11CaptureFramePoolStatics2.CreateFreeThreaded": 6,
    "IDirect3D11CaptureFramePool.Recreate": 6,
    "IDirect3D11CaptureFramePool.TryGetNextFrame": 7,
    "IDirect3D11CaptureFramePool.CreateCaptureSession": 10,
    "IDirect3D11CaptureFrame.get_Surface": 6,
    "IDirect3D11CaptureFrame.get_SystemRelativeTime": 7,
    "IDirect3D11CaptureFrame.get_ContentSize": 8,
    "IDirect3DDxgiInterfaceAccess.GetInterface": 3,
    "IClosable.Close": 6,
    "ID3D11Device.CreateTexture2D": 5,
    "ID3D11DeviceContext.Map": 14,
    "ID3D11DeviceContext.Unmap": 15,
    "ID3D11DeviceContext.CopySubresourceRegion": 46,
    "ID3D11Texture2D.GetDesc": 10,
    "ID3D11Multithread.SetMultithreadProtected": 5,
}

CONST = {
    "RO_INIT_MULTITHREADED": 1,
    "RPC_E_CHANGED_MODE": 0x80010106,
    "D3D_DRIVER_TYPE_HARDWARE": 1,
    "D3D11_CREATE_DEVICE_BGRA_SUPPORT": 0x20,
    "D3D11_SDK_VERSION": 7,
    "D3D11_USAGE_STAGING": 3,
    "D3D11_CPU_ACCESS_READ": 0x20000,
    "D3D11_MAP_READ": 1,
    "DXGI_FORMAT_B8G8R8A8_UNORM": 87,
    "DirectXPixelFormat_B8G8R8A8UIntNormalized": 87,
    "DWMWA_EXTENDED_FRAME_BOUNDS": 9,
    "GraphicsCaptureAccessKind_Borderless": 0,
    "AppCapabilityAccessStatus_DeniedBySystem": 0,
    "AppCapabilityAccessStatus_NotDeclaredByApp": 1,
    "AppCapabilityAccessStatus_DeniedByUser": 2,
    "AppCapabilityAccessStatus_UserPromptRequired": 3,
    "AppCapabilityAccessStatus_Allowed": 4,
    "AsyncStatus_Started": 0,
    "AsyncStatus_Completed": 1,
    "AsyncStatus_Canceled": 2,
    "AsyncStatus_Error": 3,
    "DPI_AWARENESS_UNAWARE": 0,
    "DPI_AWARENESS_SYSTEM_AWARE": 1,
    "DPI_AWARENESS_PER_MONITOR_AWARE": 2,
}

RC_ITEM = "Windows.Graphics.Capture.GraphicsCaptureItem"
RC_POOL = "Windows.Graphics.Capture.Direct3D11CaptureFramePool"
RC_SESSION = "Windows.Graphics.Capture.GraphicsCaptureSession"
RC_ACCESS = "Windows.Graphics.Capture.GraphicsCaptureAccess"


class SizeInt32(ctypes.Structure):          # Windows.Graphics.SizeInt32
    _fields_ = [("Width", ctypes.c_int32), ("Height", ctypes.c_int32)]


class TimeSpan(ctypes.Structure):           # Windows.Foundation.TimeSpan, 100 ns ticks
    _fields_ = [("Duration", ctypes.c_int64)]


_ASYNC = {v: k.split("_", 1)[1] for k, v in CONST.items() if k.startswith("AsyncStatus_")}
_ACCESS = {v: k.split("_", 1)[1] for k, v in CONST.items() if k.startswith("AppCapabilityAccessStatus_")}

# --------------------------------------------------------------------------- plumbing

_API = {}


def _fn(dll, name, restype, *argtypes):
    f = getattr(ctypes.WinDLL(dll), name)
    f.restype, f.argtypes = restype, list(argtypes)
    return f


def _api():
    """Flat functions, bound on first use (importing this module loads nothing)."""
    if not _API:
        _API.update(
            RoInitialize=_fn("combase", "RoInitialize", HRESULT, c_int),
            RoUninitialize=_fn("combase", "RoUninitialize", None),
            RoGetActivationFactory=_fn("combase", "RoGetActivationFactory", HRESULT,
                                       c_void_p, P(GUID), P(c_void_p)),
            WindowsCreateString=_fn("combase", "WindowsCreateString", HRESULT,
                                    ctypes.c_wchar_p, ctypes.c_uint32, P(c_void_p)),
            WindowsDeleteString=_fn("combase", "WindowsDeleteString", HRESULT, c_void_p),
            D3D11CreateDevice=_fn("d3d11", "D3D11CreateDevice", HRESULT,
                                  c_void_p, c_int, c_void_p, c_uint, c_void_p, c_uint, c_uint,
                                  P(c_void_p), P(c_int), P(c_void_p)),
            CreateDirect3D11DeviceFromDXGIDevice=_fn("d3d11", "CreateDirect3D11DeviceFromDXGIDevice", HRESULT,
                                                     c_void_p, P(c_void_p)),
            DwmGetWindowAttribute=_fn("dwmapi", "DwmGetWindowAttribute", HRESULT,
                                      wt.HWND, wt.DWORD, c_void_p, wt.DWORD),
        )
        try:                                # Windows 10 1607+
            _API["GetThreadDpiAwarenessContext"] = _fn("user32", "GetThreadDpiAwarenessContext", c_void_p)
            _API["GetAwarenessFromDpiAwarenessContext"] = _fn("user32", "GetAwarenessFromDpiAwarenessContext",
                                                              c_int, c_void_p)
        except AttributeError:
            pass
    return _API


_GUIDS = {}


def _iid(name):
    g = _GUIDS.get(name)
    if g is None:
        g = _GUIDS[name] = GUID.of(IID[name])
    return g


def _hex(hr):
    return f"0x{hr & 0xFFFFFFFF:08X}"


def _ok(hr, what):
    if hr < 0:
        raise OSError(f"{what} {_hex(hr)}")
    return hr


def _m(obj, key, restype, argtypes, *args):
    """Call method `key` ("Interface.Method") of COM pointer obj through its SLOT."""
    return vcall(obj, SLOT[key], restype, argtypes, *args)


def _qi(obj, iface):
    out = c_void_p()
    hr = _m(obj, "IUnknown.QueryInterface", HRESULT, (P(GUID), P(c_void_p)), byref(_iid(iface)), byref(out))
    return hr, out


def _close(obj):
    """IClosable.Close then nothing else (the caller releases obj)."""
    if obj is None or not obj.value:
        return None
    hr, c = _qi(obj, "IClosable")
    if hr < 0:
        return hr
    try:
        return _m(c, "IClosable.Close", HRESULT, ())
    finally:
        release(c)


def _factory(cls_name, iface):
    api = _api()
    hs = c_void_p()
    _ok(api["WindowsCreateString"](cls_name, len(cls_name), byref(hs)), "WindowsCreateString")
    try:
        f = c_void_p()
        _ok(api["RoGetActivationFactory"](hs, byref(_iid(iface)), byref(f)),
            f"RoGetActivationFactory({cls_name.rsplit('.', 1)[-1]}, {iface})")
        return f
    finally:
        api["WindowsDeleteString"](hs)


# --------------------------------------------------------------------------- the grabber

class WgcGrabber:
    """Windows.Graphics.Capture of one window, cropped to its client area on the GPU."""
    name = "wgc"

    def __init__(self, hwnd, cursor=False, border="off", request_access=False, buffers=2, first_ms=1000):
        """cursor: draw the mouse cursor into frames. border: "off" asks for no yellow border
        (IGraphicsCaptureSession3), "keep" leaves it. request_access: before that, call
        GraphicsCaptureAccess.RequestAccessAsync(Borderless) and wait up to 3 s for it.
        first_ms: how long the first grab() waits for a frame."""
        self.hwnd = int(hwnd)
        self.cursor, self.border, self.request_access = bool(cursor), border, bool(request_access)
        self.buffers, self.first_ms = int(buffers), int(first_ms)
        self.notes = {}                      # what the OS said: support, cursor, border, origin, resizes
        self.last = None                     # last Frame returned
        self.last_present = None             # SystemRelativeTime of the last frame, in seconds (QPC-based)
        self._p = []                         # COM pointers we own, released in reverse in close()
        self._ro, self._tid = False, None
        self.pool = self.session = None
        self.stage, self.stage_wh = c_void_p(), None
        try:
            self._open()
        except BaseException:
            self.close()
            raise

    def _own(self):
        p = c_void_p()
        self._p.append(p)
        return p

    # ---- open

    def _open(self):
        api = _api()
        if not user32.IsWindow(self.hwnd):
            raise OSError(f"hwnd {self.hwnd} is not a window")
        hr = api["RoInitialize"](CONST["RO_INIT_MULTITHREADED"])
        if hr in (0, 1):                     # S_OK, S_FALSE (this thread was MTA already)
            self._ro, self._tid = True, gd.kernel32.GetCurrentThreadId()
            self.notes["apartment"] = "mta" if hr == 0 else "mta (already)"
        elif hr & 0xFFFFFFFF == CONST["RPC_E_CHANGED_MODE"]:
            self.notes["apartment"] = "sta (the caller's)"
        else:
            _ok(hr, "RoInitialize")
        self.notes["dpi_awareness"] = self._dpi_awareness()

        st = _factory(RC_SESSION, "IGraphicsCaptureSessionStatics")
        try:
            ok = c_ubyte()
            _ok(_m(st, "IGraphicsCaptureSessionStatics.IsSupported", HRESULT, (P(c_ubyte),), byref(ok)),
                "GraphicsCaptureSession.IsSupported")
        finally:
            release(st)
        if not ok.value:
            raise OSError("GraphicsCaptureSession.IsSupported() is false")

        # D3D11 device -> WinRT IDirect3DDevice
        self.dev, self.ctx = self._own(), self._own()
        fl = c_int()
        _ok(api["D3D11CreateDevice"](None, CONST["D3D_DRIVER_TYPE_HARDWARE"], None,
                                     CONST["D3D11_CREATE_DEVICE_BGRA_SUPPORT"], None, 0, CONST["D3D11_SDK_VERSION"],
                                     byref(self.dev), byref(fl), byref(self.ctx)), "D3D11CreateDevice")
        self.notes["feature_level"] = hex(fl.value)
        self.notes["multithread_protected"] = self._protect()
        hr, dxgi_dev = _qi(self.dev, "IDXGIDevice")
        _ok(hr, "QueryInterface(IDXGIDevice)")
        insp = c_void_p()
        try:
            _ok(api["CreateDirect3D11DeviceFromDXGIDevice"](dxgi_dev, byref(insp)),
                "CreateDirect3D11DeviceFromDXGIDevice")
        finally:
            release(dxgi_dev)
        try:
            hr, wdev = _qi(insp, "IDirect3DDevice")
            self._p.append(wdev)
            _ok(hr, "QueryInterface(IDirect3DDevice)")
        finally:
            release(insp)
        self.wdev = wdev

        # the capture item for the window
        interop = _factory(RC_ITEM, "IGraphicsCaptureItemInterop")
        self.item = self._own()
        try:
            _ok(_m(interop, "IGraphicsCaptureItemInterop.CreateForWindow", HRESULT,
                   (wt.HWND, P(GUID), P(c_void_p)), self.hwnd, byref(_iid("IGraphicsCaptureItem")), byref(self.item)),
                "CreateForWindow")
        finally:
            release(interop)
        size = SizeInt32()
        _ok(_m(self.item, "IGraphicsCaptureItem.get_Size", HRESULT, (P(SizeInt32),), byref(size)),
            "GraphicsCaptureItem.Size")
        self.notes["item_size"] = [size.Width, size.Height]
        size = SizeInt32(max(size.Width, 1), max(size.Height, 1))       # a minimised window may report 0x0
        self.pool_size = (size.Width, size.Height)

        # frame pool, session, options, start
        st2 = _factory(RC_POOL, "IDirect3D11CaptureFramePoolStatics2")
        self.pool = self._own()
        try:
            _ok(_m(st2, "IDirect3D11CaptureFramePoolStatics2.CreateFreeThreaded", HRESULT,
                   (c_void_p, c_int, ctypes.c_int32, SizeInt32, P(c_void_p)),
                   self.wdev, CONST["DirectXPixelFormat_B8G8R8A8UIntNormalized"], self.buffers, size,
                   byref(self.pool)), "Direct3D11CaptureFramePool.CreateFreeThreaded")
        finally:
            release(st2)
        self.session = self._own()
        _ok(_m(self.pool, "IDirect3D11CaptureFramePool.CreateCaptureSession", HRESULT, (c_void_p, P(c_void_p)),
               self.item, byref(self.session)), "CreateCaptureSession")
        self.notes["cursor"] = self._set_cursor()
        self.notes["border"] = self._set_border()
        _ok(_m(self.session, "IGraphicsCaptureSession.StartCapture", HRESULT, ()), "StartCapture")
        self.t_start = time.perf_counter()

    def _dpi_awareness(self):
        api = _api()
        if "GetThreadDpiAwarenessContext" not in api:
            return None
        a = api["GetAwarenessFromDpiAwarenessContext"](api["GetThreadDpiAwarenessContext"]())
        return {CONST["DPI_AWARENESS_UNAWARE"]: "unaware (crop will be wrong at >100% scaling)",
                CONST["DPI_AWARENESS_SYSTEM_AWARE"]: "system",
                CONST["DPI_AWARENESS_PER_MONITOR_AWARE"]: "per-monitor"}.get(a, a)

    def _protect(self):
        """ID3D11Multithread::SetMultithreadProtected(TRUE): WGC's free-threaded pool touches our
        device from its own thread (inferred), so serialise the immediate context."""
        for src, label in ((self.dev, "device"), (self.ctx, "context")):
            hr, mt = _qi(src, "ID3D11Multithread")
            if hr >= 0:
                try:
                    _m(mt, "ID3D11Multithread.SetMultithreadProtected", wt.BOOL, (wt.BOOL,), True)
                    return label
                finally:
                    release(mt)
        return False

    def _set_cursor(self):
        hr, s2 = _qi(self.session, "IGraphicsCaptureSession2")
        if hr < 0:
            return {"supported": False, "qi": _hex(hr)}
        try:
            put = _m(s2, "IGraphicsCaptureSession2.put_IsCursorCaptureEnabled", HRESULT, (c_ubyte,),
                     1 if self.cursor else 0)
            b = c_ubyte(255)
            hr2 = _m(s2, "IGraphicsCaptureSession2.get_IsCursorCaptureEnabled", HRESULT, (P(c_ubyte),), byref(b))
            return {"put": _hex(put), "readback": bool(b.value) if hr2 >= 0 else _hex(hr2)}
        finally:
            release(s2)

    def _set_border(self):
        if self.border == "keep":
            return {"asked": "keep"}
        out = {"asked": "off"}
        if self.request_access:
            out["access"] = self._request_borderless()
        hr, s3 = _qi(self.session, "IGraphicsCaptureSession3")
        if hr < 0:
            out.update(supported=False, qi=_hex(hr))
            return out
        try:
            out["put"] = _hex(_m(s3, "IGraphicsCaptureSession3.put_IsBorderRequired", HRESULT, (c_ubyte,), 0))
            b = c_ubyte(255)
            hr2 = _m(s3, "IGraphicsCaptureSession3.get_IsBorderRequired", HRESULT, (P(c_ubyte),), byref(b))
            out["readback"] = bool(b.value) if hr2 >= 0 else _hex(hr2)
        finally:
            release(s3)
        return out

    def _request_borderless(self, timeout_s=3.0):
        """GraphicsCaptureAccess.RequestAccessAsync(Borderless), polled through IAsyncInfo."""
        try:
            acc = _factory(RC_ACCESS, "IGraphicsCaptureAccessStatics")
        except OSError as e:
            return {"error": str(e)}
        op, info = c_void_p(), c_void_p()
        t0 = time.perf_counter()
        try:
            hr = _m(acc, "IGraphicsCaptureAccessStatics.RequestAccessAsync", HRESULT, (c_int, P(c_void_p)),
                    CONST["GraphicsCaptureAccessKind_Borderless"], byref(op))
            if hr < 0:
                return {"RequestAccessAsync": _hex(hr)}
            hr, info = _qi(op, "IAsyncInfo")
            if hr < 0:
                return {"IAsyncInfo": _hex(hr)}
            st = c_int(CONST["AsyncStatus_Started"])
            while True:
                _ok(_m(info, "IAsyncInfo.get_Status", HRESULT, (P(c_int),), byref(st)), "IAsyncInfo.Status")
                if st.value != CONST["AsyncStatus_Started"] or time.perf_counter() - t0 > timeout_s:
                    break
                time.sleep(0.01)
            out = {"status": _ASYNC.get(st.value, st.value), "ms": round((time.perf_counter() - t0) * 1000)}
            if st.value == CONST["AsyncStatus_Completed"]:
                r = c_int(-1)
                hr = _m(op, "IAsyncOperation_AppCapabilityAccessStatus.GetResults", HRESULT, (P(c_int),), byref(r))
                out["result"] = _ACCESS.get(r.value, r.value) if hr >= 0 else _hex(hr)
            elif st.value == CONST["AsyncStatus_Error"]:
                e = ctypes.c_long()
                _m(info, "IAsyncInfo.get_ErrorCode", HRESULT, (P(ctypes.c_long),), byref(e))
                out["error"] = _hex(e.value)
            elif st.value == CONST["AsyncStatus_Started"]:
                _m(info, "IAsyncInfo.Cancel", HRESULT, ())
                out["timeout"] = True
            return out
        finally:
            if info.value:
                _m(info, "IAsyncInfo.Close", HRESULT, ())
            release(info)
            release(op)
            release(acc)

    # ---- grab

    def grab(self, wait_ms=None):
        """The newest frame; if none is pending, the last one again with dup=True. The first
        call waits up to first_ms for a frame (WGC delivers the first one asynchronously)."""
        if wait_ms is None:
            wait_ms = 0 if self.last is not None else self.first_ms
        deadline = time.perf_counter() + wait_ms / 1000.0
        while True:
            f = self._take()
            if f is not None:
                self.last = f
                return f
            if time.perf_counter() >= deadline:
                break
            time.sleep(0.002)
        if not user32.IsWindow(self.hwnd):
            raise OSError("the captured window is gone")
        if self.last is not None:
            return Frame(self.last.w, self.last.h, self.last.data, time.perf_counter(), True)
        raise OSError(f"WGC delivered no frame in {wait_ms} ms (minimised: {bool(user32.IsIconic(self.hwnd))})")

    def _newest(self):
        """Drain the pool: keep the newest frame, close the older ones (they free pool buffers)."""
        newest = None
        for _ in range(self.buffers + 2):
            fr = c_void_p()
            _ok(_m(self.pool, "IDirect3D11CaptureFramePool.TryGetNextFrame", HRESULT, (P(c_void_p),), byref(fr)),
                "TryGetNextFrame")
            if not fr.value:
                break
            if newest is not None:
                _close(newest)
                release(newest)
                self.notes["drained"] = self.notes.get("drained", 0) + 1
            newest = fr
        return newest

    def _take(self):
        """One Frame from the newest pending WGC frame, or None (nothing new, minimised, mid-resize)."""
        fr = self._newest()
        if fr is None:
            return None
        surf, acc, tex = c_void_p(), c_void_p(), c_void_p()
        try:
            cs, ts = SizeInt32(), TimeSpan()
            _ok(_m(fr, "IDirect3D11CaptureFrame.get_ContentSize", HRESULT, (P(SizeInt32),), byref(cs)),
                "Frame.ContentSize")
            if _m(fr, "IDirect3D11CaptureFrame.get_SystemRelativeTime", HRESULT, (P(TimeSpan),), byref(ts)) >= 0:
                self.last_present = ts.Duration / 1e7
            content = (cs.Width, cs.Height)
            if content != self.pool_size and cs.Width > 0 and cs.Height > 0:
                _ok(_m(self.pool, "IDirect3D11CaptureFramePool.Recreate", HRESULT,
                       (c_void_p, c_int, ctypes.c_int32, SizeInt32),
                       self.wdev, CONST["DirectXPixelFormat_B8G8R8A8UIntNormalized"], self.buffers, cs),
                    "FramePool.Recreate")
                self.pool_size = content
                self.notes["recreated"] = self.notes.get("recreated", 0) + 1
            if user32.IsIconic(self.hwnd):
                self.notes["minimised_frames"] = self.notes.get("minimised_frames", 0) + 1
                return None
            _ok(_m(fr, "IDirect3D11CaptureFrame.get_Surface", HRESULT, (P(c_void_p),), byref(surf)), "Frame.Surface")
            hr, acc = _qi(surf, "IDirect3DDxgiInterfaceAccess")
            _ok(hr, "QueryInterface(IDirect3DDxgiInterfaceAccess)")
            _ok(_m(acc, "IDirect3DDxgiInterfaceAccess.GetInterface", HRESULT, (P(GUID), P(c_void_p)),
                   byref(_iid("ID3D11Texture2D")), byref(tex)), "GetInterface(ID3D11Texture2D)")
            d = D3D11_TEXTURE2D_DESC()
            _m(tex, "ID3D11Texture2D.GetDesc", None, (P(D3D11_TEXTURE2D_DESC),), byref(d))
            if d.Format != CONST["DXGI_FORMAT_B8G8R8A8_UNORM"]:
                raise OSError(f"frame texture format {d.Format} is not BGRA8")
            box = self._box(content, (d.Width, d.Height))
            if box is None:
                return None
            self._stage(box.right - box.left, box.bottom - box.top)
            _m(self.ctx, "ID3D11DeviceContext.CopySubresourceRegion", None,
               (c_void_p, c_uint, c_uint, c_uint, c_uint, c_void_p, c_uint, P(D3D11_BOX)),
               self.stage, 0, 0, 0, 0, tex, 0, byref(box))
            return self._read()              # Map waits for the copy, so the buffer goes back to the pool clean
        finally:
            release(tex)
            release(acc)
            release(surf)
            _close(fr)
            release(fr)

    def _frame_bounds(self):
        r = wt.RECT()
        hr = _api()["DwmGetWindowAttribute"](self.hwnd, CONST["DWMWA_EXTENDED_FRAME_BOUNDS"], byref(r),
                                             ctypes.sizeof(r))
        if hr < 0:
            user32.GetWindowRect(self.hwnd, byref(r))
        return r.left, r.top, r.right, r.bottom

    def _box(self, content, tex_wh):
        """The client area inside the captured image, or None when it doesn't fit (a resize in flight)."""
        fl, ft, fr_, fb = self._frame_bounds()
        cr = wt.RECT()
        user32.GetClientRect(self.hwnd, byref(cr))
        p = wt.POINT(0, 0)
        user32.ClientToScreen(self.hwnd, byref(p))
        x0, y0, w, h = p.x - fl, p.y - ft, cr.right - cr.left, cr.bottom - cr.top
        if "origin" not in self.notes:       # the inferred origin, as the first frame saw it
            self.notes["origin"] = {"content": list(content), "frame_bounds_size": [fr_ - fl, fb - ft],
                                    "client_offset": [x0, y0], "client_size": [w, h], "texture": list(tex_wh)}
        lw, lh = min(content[0], tex_wh[0]), min(content[1], tex_wh[1])
        bx0, by0, bx1, by1 = max(x0, 0), max(y0, 0), min(x0 + w, lw), min(y0 + h, lh)
        if w <= 0 or h <= 0 or bx1 <= bx0 or by1 <= by0 or bx1 - bx0 < w - 2 or by1 - by0 < h - 2:
            self.notes["misfit"] = self.notes.get("misfit", 0) + 1
            return None
        return D3D11_BOX(bx0, by0, 0, bx1, by1, 1)

    def _stage(self, w, h):
        if self.stage_wh == (w, h) and self.stage.value:
            return
        release(self.stage)
        self.stage_wh = None
        td = D3D11_TEXTURE2D_DESC(w, h, 1, 1, CONST["DXGI_FORMAT_B8G8R8A8_UNORM"], 1, 0, CONST["D3D11_USAGE_STAGING"],
                                  0, CONST["D3D11_CPU_ACCESS_READ"], 0)
        _ok(_m(self.dev, "ID3D11Device.CreateTexture2D", HRESULT,
               (P(D3D11_TEXTURE2D_DESC), c_void_p, P(c_void_p)), byref(td), None, byref(self.stage)),
            "CreateTexture2D(staging)")
        self.stage_wh = (w, h)

    def _read(self):
        w, h = self.stage_wh
        m = D3D11_MAPPED_SUBRESOURCE()
        _ok(_m(self.ctx, "ID3D11DeviceContext.Map", HRESULT,
               (c_void_p, c_uint, c_uint, c_uint, P(D3D11_MAPPED_SUBRESOURCE)),
               self.stage, 0, CONST["D3D11_MAP_READ"], 0, byref(m)), "Map")
        try:
            row = w * 4
            if m.RowPitch == row:
                data = ctypes.string_at(m.pData, row * h)
            else:
                data = b"".join(ctypes.string_at(m.pData + y * m.RowPitch, row) for y in range(h))
        finally:
            _m(self.ctx, "ID3D11DeviceContext.Unmap", None, (c_void_p, c_uint), self.stage, 0)
        return Frame(w, h, data, time.perf_counter(), False)

    # ---- close

    def close(self):
        """Close the session and the pool (IClosable), release everything; safe to call twice."""
        for p in (self.session, self.pool):
            try:
                _close(p)
            except OSError:
                pass
        release(self.stage)
        for p in reversed(self._p):
            release(p)
        self._p = []
        if self._ro and gd.kernel32.GetCurrentThreadId() == self._tid:
            _api()["RoUninitialize"]()
        self._ro = False

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


# --------------------------------------------------------------------------- live test (later, granted window only)

def main(argv=None):
    """Grab N frames from --hwnd on a fixed clock and print one JSON summary.
    STARTS A CAPTURE SESSION: Windows may draw a yellow border round the window."""
    import argparse
    import json
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument("--hwnd", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--interval-ms", type=int, default=50)
    ap.add_argument("--out", help="folder for first.png and last.png")
    ap.add_argument("--border", choices=("off", "keep"), default="off")
    ap.add_argument("--request-access", action="store_true", help="RequestAccessAsync(Borderless) first")
    ap.add_argument("--cursor", action="store_true", help="draw the cursor into frames")
    ap.add_argument("--mem-mb", type=int, default=512)
    a = ap.parse_args(argv)
    capped = gd.memory_cap(a.mem_mb)
    dpi = gd.set_dpi_aware()
    if not user32.IsWindow(a.hwnd):
        print(json.dumps({"error": f"hwnd {a.hwnd} is not a window"}))
        return gd.EXIT_NOGAME
    info = gd.window_info(a.hwnd)
    t = time.perf_counter()
    g = WgcGrabber(a.hwnd, cursor=a.cursor, border=a.border, request_access=a.request_access)
    rows, first, last = [], None, None
    try:
        open_ms = (time.perf_counter() - t) * 1000
        t0 = time.perf_counter()
        for i in range(a.n):
            wait = t0 + i * a.interval_ms / 1000.0 - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
            t = time.perf_counter()
            f = g.grab()
            done = time.perf_counter()
            lag = None if f.dup or g.last_present is None else round((done - g.last_present) * 1000, 1)
            rows.append({"i": i, "grab_ms": round((done - t) * 1000, 2), "dup": f.dup, "wh": [f.w, f.h],
                         "blank": f.blank(), "lag_ms": lag})
            first = first or f
            last = f
        if a.out and first:
            os.makedirs(a.out, exist_ok=True)
            gd.png_write(os.path.join(a.out, "first.png"), first)
            gd.png_write(os.path.join(a.out, "last.png"), last)
    finally:
        g.close()
    fresh = sorted(r["grab_ms"] for r in rows if not r["dup"])
    print(json.dumps({
        "window": {k: info[k] for k in ("exe", "title", "client", "mode_guess", "minimized", "foreground")},
        "dpi": dpi, "capped": capped, "open_ms": round(open_ms, 1), "notes": g.notes,
        "frames": len(rows), "dups": sum(r["dup"] for r in rows), "blank": sum(r["blank"] for r in rows),
        "sizes": sorted({tuple(r["wh"]) for r in rows}), "client_wh": info["client"][2:],
        "fresh_grab_ms": {"median": fresh[len(fresh) // 2] if fresh else None, "max": fresh[-1] if fresh else None},
        "rows": rows,
    }, indent=1, default=list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
