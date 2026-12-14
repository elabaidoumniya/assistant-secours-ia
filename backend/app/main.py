from fastapi import FastAPI

app = FastAPI(title="Assistant de secours IA")


@app.get("/api/health")
def health():
    return {"status": "ok"}