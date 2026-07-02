import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

app = FastAPI(title="NeuralRank AI Candidate Dashboard")

# Paths
TOP_100_FILE = Path("top_100.json")

@app.get("/api/candidates")
def get_candidates():
    """Return the pre-computed top 100 candidates with rich profiles."""
    if not TOP_100_FILE.exists():
        return JSONResponse(
            status_code=500, 
            content={"error": "top_100.json not found. Run extract_top_100.py first."}
        )
    
    with open(TOP_100_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data

# Serve the static frontend (HTML, CSS, JS) at the root
# Mount this last so the API routes take precedence
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
