from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from backend.app.api.routes import router
from backend.app.config import settings
from backend.app.sessions.ws import ws_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from backend.app.audio.stt import stt_engine

    stt_engine.ensure_loaded()
    print("\n" + "=" * 64)
    print(" Local Meeting Assistant — Backend Service Ready (Step 3.1)")
    print(f" Listening on: http://{settings.bind_host}:{settings.bind_port}")
    print(f" STT Model: {stt_engine.model_name} ({stt_engine.device}/{stt_engine.compute_type}, loaded in {stt_engine.load_time_ms} ms)")
    print(f" SESSION_TOKEN: {settings.session_token}")
    print(" Paste this SESSION_TOKEN into the Chrome extension popup.")
    print("=" * 64 + "\n", flush=True)
    yield


app = FastAPI(
    title="Local Meeting Assistant Companion API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def enforce_extension_origin_and_cors(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and not settings.is_origin_allowed(origin):
        return JSONResponse(
            status_code=403,
            content={"detail": f"Origin '{origin}' is not permitted. Only the Chrome extension is allowed."},
        )

    if request.method == "OPTIONS":
        response = JSONResponse(status_code=200, content={"ok": True})
    else:
        response = await call_next(request)

    if origin and settings.is_origin_allowed(origin):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Session-Token"
        response.headers["Vary"] = "Origin"

    return response


app.include_router(router)
app.include_router(ws_router)
