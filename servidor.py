import asyncio
import websockets
import json
import os
from websockets.asyncio.server import serve

sesiones = {}

# -------------------------------
# Handler principal
# -------------------------------
async def handler(websocket):
    try:
        mensaje_inicial = await asyncio.wait_for(websocket.recv(), timeout=5)
        datos = json.loads(mensaje_inicial)

        rol = datos.get("rol")
        codigo = datos.get("codigo")

        if not rol or not codigo:
            await websocket.close()
            return

        # -------------------------------
        # HOST
        # -------------------------------
        if rol == "host":
            sesiones[codigo] = {"host": websocket, "viewers": []}
            print(f"[+] Host conectado: {codigo}")

            try:
                async for frame in websocket:
                    if codigo in sesiones:
                        viewers = sesiones[codigo]["viewers"]
                        if viewers:
                            await asyncio.gather(
                                *[v.send(frame) for v in viewers],
                                return_exceptions=True
                            )
            finally:
                print(f"[-] Host desconectado: {codigo}")
                if codigo in sesiones:
                    del sesiones[codigo]

        # -------------------------------
        # VIEWER
        # -------------------------------
        elif rol == "viewer":
            if codigo not in sesiones:
                await websocket.send(json.dumps({"error": "Código no encontrado"}))
                await websocket.close()
                return

            sesiones[codigo]["viewers"].append(websocket)
            print(f"[+] Viewer conectado a {codigo}")

            try:
                await sesiones[codigo]["host"].send(
                    json.dumps({"evento": "viewer_conectado"})
                )
            except:
                pass

            try:
                await websocket.wait_closed()
            finally:
                print(f"[-] Viewer desconectado de {codigo}")
                if codigo in sesiones and websocket in sesiones[codigo]["viewers"]:
                    sesiones[codigo]["viewers"].remove(websocket)

    except asyncio.TimeoutError:
        print("⏱️ Conexión sin datos iniciales (ignorada)")
    except websockets.exceptions.ConnectionClosed:
        pass
    except Exception as e:
        print(f"⚠️ Error controlado: {e}")


# -------------------------------
# Health check compatible nuevo websockets
# -------------------------------
async def health_check(connection, request):
    try:
        headers = request.headers

        if headers.get("Upgrade", "").lower() != "websocket":
            return connection.respond(200, "OK\n")

    except Exception as e:
        print(f"Health check ignorado: {e}")
        return connection.respond(200, "OK\n")


# -------------------------------
# Wrapper seguro
# -------------------------------
async def safe_handler(websocket):
    try:
        await handler(websocket)
    except Exception as e:
        print(f"⚠️ Conexión inválida ignorada: {e}")


# -------------------------------
# Main
# -------------------------------
async def main():
    puerto = int(os.environ.get("PORT", 8765))
    print(f"🚀 Servidor corriendo en puerto {puerto}")

    async with serve(
        safe_handler,
        "0.0.0.0",
        puerto,
        process_request=health_check
    ):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())