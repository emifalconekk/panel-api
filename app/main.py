from fastapi import FastAPI

app = FastAPI(title="panel-api")


@app.get("/health")
def health():
    return {"estado": "ok"}
