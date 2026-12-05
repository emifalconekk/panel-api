from fastapi import FastAPI

from app.hoy.rutas import router as rutas_de_hoy

app = FastAPI(title="panel-api")
app.include_router(rutas_de_hoy)


@app.get("/health")
def health():
    return {"estado": "ok"}
