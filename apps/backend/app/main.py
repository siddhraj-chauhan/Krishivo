from fastapi import FastAPI

app = FastAPI()

@app.get("/api/v1/system/health/live")
def health_live():
    return {"status": "ok"}
