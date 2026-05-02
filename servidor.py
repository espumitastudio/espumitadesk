import asyncio
import websockets
import json
import os
from http import HTTPStatus

sesiones = {}

async def handler(websocket):
    mensaje_inicial = await websocket.recv()
    datos = json.loads(mensaje_inicial)
    rol = datos.get("rol")
    codigo = datos.get("codigo")

    if rol == "host":
        sesiones[codigo] = {"host": websocket, "viewers": []}
        print(f"[+] Host conectado: {codigo}")
        try:
            async for frame in websocket:
                if codigo in sesiones:
                    viewers = sesiones[codigo]["viewers"]
                    if viewers:
                        await asyncio.gather(*[v.send(frame) for v in viewers], return_exceptions=True)
        finally:
            if codigo in sesiones:
                del sesiones[codigo]
            print(f"[-] Host desconectado: {codigo}")

    elif rol == "viewer":
        if codigo not in sesiones:
            await websocket.send(json.dumps({"error": "Código no encontrado"}))
            return

        sesiones[codigo]["viewers"].append(websocket)
        print(f"[+] Viewer conectado: {codigo}")

        host = sesiones[codigo]["host"]
        await host.send(json.dumps({"evento": "viewer_conectado"}))

        try:
            await websocket.wait_closed()
        finally:
            if codigo in sesiones:
                sesiones[codigo]["viewers"].remove(websocket)
            print(f"[-] Viewer desconectado: {codigo}")

async def health_check(path, request_headers):
    if request_headers.get("Upgrade", "").lower() != "websocket":
        return HTTPStatus.OK, [("Content-Type", "text/plain")], b"EspumitaDesk OK\n"

async def main():
    puerto = int(os.environ.get("PORT", 8765))
    print(f"Servidor iniciado en puerto {puerto}")
    async with websockets.serve(handler, "0.0.0.0", puerto, process_request=health_check):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
