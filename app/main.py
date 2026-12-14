from fastapi import FastAPI

app = FastAPI(title="Call Events Service")

@app.get("/health")
def health():
    return {"status": "ok"}
