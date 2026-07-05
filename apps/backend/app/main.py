from fastapi import FastAPI

app = FastAPI()

@app.get("/api/v1/system/health/live")
def health_live() -> dict[str, str]:
    return {"status": "ok"}
