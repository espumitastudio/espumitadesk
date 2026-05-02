import asyncio
import websockets
import json

# Diccionario: código -> {host, viewers}
sesiones = {}

async def handler(websocket):
    mensaje_inicial = await websocket.recv()
    datos = json.loads(mensaje_inicial)
    rol = datos.get("rol")
    codigo = datos.get("codigo")

    if rol == "host":
        # El host se registra con su código
        sesiones[codigo] = {"host": websocket, "viewers": []}
        print(f"[+] Host conectado con código: {codigo}")
        try:
            async for frame in websocket:
                # Reenviar frame a todos los viewers conectados
                if codigo in sesiones:
                    viewers = sesiones[codigo]["viewers"]
                    if viewers:
                        await asyncio.gather(*[v.send(frame) for v in viewers], return_exceptions=True)
        finally:
            if codigo in sesiones:
                del sesiones[codigo]
            print(f"[-] Host desconectado: {codigo}")

    elif rol == "viewer":
        # El viewer se une a una sesión existente
        if codigo not in sesiones:
            await websocket.send(json.dumps({"error": "Código no encontrado"}))
            return

        sesiones[codigo]["viewers"].append(websocket)
        print(f"[+] Viewer conectado a sesión: {codigo}")

        # Notificar al host que hay un viewer
        host = sesiones[codigo]["host"]
        await host.send(json.dumps({"evento": "viewer_conectado"}))

        try:
            await websocket.wait_closed()
        finally:
            if codigo in sesiones:
                sesiones[codigo]["viewers"].remove(websocket)
            print(f"[-] Viewer desconectado de sesión: {codigo}")

async def main():
    print("Servidor relay iniciado en ws://localhost:8765")
    print("Para acceso remoto, despliega esto en un servidor con IP pública")
    async with websockets.serve(handler, "0.0.0.0", 8765):
        await asyncio.Future()  # Corre indefinidamente

if __name__ == "__main__":
    asyncio.run(main())
