import asyncio
import websockets
import json
import os
from websockets.server import serve

sesiones = {}

async def handler(websocket):
    try:
        mensaje_inicial = await websocket.recv()
        datos = json.loads(mensaje_inicial)
        rol = datos.get("rol")
        codigo = datos.get("codigo")

        if rol == "host":
            sesiones[codigo] = {"host": websocket, "viewers": []}
            print(f"[+] Host: {codigo}")
            try:
                async for frame in websocket:
                    if codigo in sesiones:
                        viewers = sesiones[codigo]["viewers"]
                        if viewers:
                            await asyncio.gather(*[v.send(frame) for v in viewers], return_exceptions=True)
            finally:
                if codigo in sesiones:
                    del sesiones[codigo]

        elif rol == "viewer":
            if codigo not in sesiones:
                await websocket.send(json.dumps({"error": "Código no encontrado"}))
                return
            sesiones[codigo]["viewers"].append(websocket)
            await sesiones[codigo]["host"].send(json.dumps({"evento": "viewer_conectado"}))
            try:
                await websocket.wait_closed()
            finally:
                if codigo in sesiones and websocket in sesiones[codigo]["viewers"]:
                    sesiones[codigo]["viewers"].remove(websocket)
    except Exception as e:
        print(f"Error: {e}")

async def health_check(connection, request):
    if request.headers.get("upgrade", "").lower() != "websocket":
        from websockets.http11 import Response
        from http import HTTPStatus
        return connection.respond(HTTPStatus.OK, "OK\n")

async def main():
    puerto = int(os.environ.get("PORT", 8765))
    print(f"Servidor en puerto {puerto}")
    async with serve(handler, "0.0.0.0", puerto, process_request=health_check):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
