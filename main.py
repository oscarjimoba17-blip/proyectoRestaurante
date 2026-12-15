import asyncio
import contextlib
import ctypes
import json
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from contextlib import asynccontextmanager
from ctypes import wintypes

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel
from zeroconf import ServiceInfo, Zeroconf


BASE_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
if getattr(sys, "frozen", False):
    STATE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "POSRestaurante"
    STATE_DIR.mkdir(parents=True, exist_ok=True)
else:
    STATE_DIR = BASE_DIR
STATE_FILE = STATE_DIR / "restaurant_state.json"
DEFAULT_STATE = {"data": {"mesas": {}, "barra": {}}, "papelera": [], "comandasCocina": [], "ventas": [], "cierresCaja": {}, "usuariosCaja": []}
STATE_MAGIC = b"POSREST-DPAPI-V1\n"
state_lock = asyncio.Lock()
clients: set[WebSocket] = set()


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _windows_dpapi(data: bytes, decrypt: bool = False) -> bytes:
    if os.name != "nt":
        raise RuntimeError("El cifrado del archivo de datos requiere Windows DPAPI.")

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    blob_pointer = ctypes.POINTER(DATA_BLOB)
    crypt_function = crypt32.CryptUnprotectData if decrypt else crypt32.CryptProtectData
    if decrypt:
        crypt_function.argtypes = [blob_pointer, ctypes.POINTER(wintypes.LPWSTR), blob_pointer,
                                  wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, blob_pointer]
    else:
        crypt_function.argtypes = [blob_pointer, wintypes.LPCWSTR, blob_pointer,
                                  wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, blob_pointer]
    crypt_function.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL

    source_buffer = ctypes.create_string_buffer(data)
    source_blob = DATA_BLOB(len(data), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_byte)))
    output_blob = DATA_BLOB()
    description = wintypes.LPWSTR()
    if decrypt:
        success = crypt_function(ctypes.byref(source_blob), ctypes.byref(description), None,
                                 None, None, 0x1, ctypes.byref(output_blob))
    else:
        success = crypt_function(ctypes.byref(source_blob), "POS Restaurante", None,
                                 None, None, 0x1, ctypes.byref(output_blob))
    if not success:
        error = ctypes.get_last_error()
        raise OSError(error, "Windows no pudo descifrar o proteger el archivo de datos.")
    try:
        return ctypes.string_at(output_blob.pbData, output_blob.cbData)
    finally:
        kernel32.LocalFree(output_blob.pbData)
        if description:
            kernel32.LocalFree(description)


def write_state_file(value: dict) -> None:
    plaintext = json.dumps(value, ensure_ascii=False).encode("utf-8")
    encrypted = STATE_MAGIC + _windows_dpapi(plaintext)
    temp_file = STATE_FILE.with_name(STATE_FILE.name + ".tmp")
    try:
        temp_file.write_bytes(encrypted)
        os.replace(temp_file, STATE_FILE)
    finally:
        if temp_file.exists():
            temp_file.unlink()


def get_lan_ip():
    """Find the IPv4 address Windows uses for the default network route."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect only selects the route; it does not send a packet.
        probe.connect(("8.8.8.8", 80))
        return probe.getsockname()[0]
    finally:
        probe.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    zeroconf = None
    service = None
    try:
        address = get_lan_ip()
        zeroconf = Zeroconf()
        service = ServiceInfo(
            "_http._tcp.local.",
            "POS Restaurante._http._tcp.local.",
            addresses=[socket.inet_aton(address)],
            port=8000,
            server="pos-restaurante.local.",
            properties={"path": "/"},
        )
        await asyncio.to_thread(zeroconf.register_service, service)
        print(f"Nombre local anunciado: http://pos-restaurante.local:8000 (IP {address})")
    except Exception as exc:
        # mDNS is optional: the POS must still start if the network blocks it.
        print(f"No se pudo anunciar el nombre .local: {exc}")

    try:
        yield
    finally:
        if zeroconf:
            with contextlib.suppress(Exception):
                if service:
                    await asyncio.to_thread(zeroconf.unregister_service, service)
            await asyncio.to_thread(zeroconf.close)


def read_state():
    if not STATE_FILE.exists():
        return DEFAULT_STATE.copy()
    try:
        raw = STATE_FILE.read_bytes()
    except OSError as exc:
        raise RuntimeError(f"No se pudo leer {STATE_FILE}.") from exc

    encrypted = raw.startswith(STATE_MAGIC)
    try:
        plaintext = _windows_dpapi(raw[len(STATE_MAGIC):], decrypt=True) if encrypted else raw
    except OSError as exc:
        raise RuntimeError(
            "Windows no pudo descifrar el archivo. Inicia el POS con la misma cuenta de Windows "
            "que lo cifró y con su perfil cargado. El archivo se conservó sin cambios."
        ) from exc

    try:
        saved = json.loads(plaintext.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"El archivo {STATE_FILE} no contiene datos válidos; se conservó sin cambios.") from exc

    loaded = {**DEFAULT_STATE, **saved}
    if not encrypted:
        # Migrate existing plaintext state in place on the first startup with this version.
        try:
            write_state_file(loaded)
        except OSError as exc:
            raise RuntimeError(
                "Windows no pudo cifrar restaurant_state.json. El JSON original se conservó. "
                "Inicia el POS con tu cuenta interactiva de Windows."
            ) from exc
    return loaded


state = read_state()
state.setdefault("revision", 0)
app = FastAPI(title="POS Restaurante", lifespan=lifespan)


class StatePayload(BaseModel):
    data: dict
    papelera: list = []
    comandasCocina: list = []
    ventas: list = []
    cierresCaja: dict = {}
    usuariosCaja: list = []
    revision: int = 0


@app.get("/")
async def home():
    return FileResponse(
        RESOURCE_DIR / "index.html",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/api/state")
async def get_state():
    return state


async def broadcast_state():
    disconnected = []
    for client in clients.copy():
        try:
            await client.send_json(state)
        except (RuntimeError, WebSocketDisconnect):
            disconnected.append(client)
    for client in disconnected:
        clients.discard(client)


@app.put("/api/state")
async def put_state(payload: StatePayload):
    global state
    async with state_lock:
        if payload.revision != state.get("revision", 0):
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=409, content=state)
        new_state = payload.model_dump()
        new_state["revision"] = state.get("revision", 0) + 1
        write_state_file(new_state)
        state = new_state
        await broadcast_state()
    return {"ok": True}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.add(websocket)
    await websocket.send_json(state)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        clients.discard(websocket)


if __name__ == "__main__":
    import uvicorn

    threading.Timer(1.5, webbrowser.open, args=("http://127.0.0.1:8000",)).start()
    uvicorn.run(app, host="0.0.0.0", port=8000)
