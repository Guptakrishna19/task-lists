"""
Day 43 — FastAPI Exercises
Covers:
1. Path parameters (/items/{item_id})
2. Query parameters (/items?skip=0&limit=5&category=...)
3. Pydantic request/response models (/notes)
4. Loading a saved model once at startup using lifespan (/model-info)

Run with:
    uvicorn exercises:app --reload
Then open:
    http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
from pathlib import Path
import pickle
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

MODEL_PATH = (
    Path(__file__).resolve().parents[3]
    / "week04-machine-learning"
    / "day-7"
    / "day-28"
    / "best_model.pkl"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the saved model once when the server starts."""
    if MODEL_PATH.exists():
        with open(MODEL_PATH, "rb") as f:
            app.state.model = pickle.load(f)
    else:
        app.state.model = None
    yield
    app.state.model = None


app = FastAPI(title="Day 43 FastAPI Exercises", version="1.0.0", lifespan=lifespan)

# Simple in-memory items for path/query param practice
SAMPLE_ITEMS = [
    {"id": 1, "name": "House A", "category": "coastal"},
    {"id": 2, "name": "House B", "category": "inland"},
    {"id": 3, "name": "House C", "category": "coastal"},
    {"id": 4, "name": "House D", "category": "mountain"},
]


# 1. Path parameter example
@app.get("/items/{item_id}")
def get_item(item_id: int):
    for item in SAMPLE_ITEMS:
        if item["id"] == item_id:
            return item
    raise HTTPException(status_code=404, detail=f"Item {item_id} not found.")


# 2. Query parameters example
@app.get("/items")
def list_items(
    category: Optional[str] = Query(default=None, description="Filter by category"),
    limit: int = Query(default=10, ge=1, le=50, description="Max items to return"),
):
    results = SAMPLE_ITEMS
    if category:
        results = [item for item in results if item["category"] == category.lower()]
    return {"count": len(results[:limit]), "items": results[:limit]}


# 3. Pydantic request & response models example
class NoteRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    text: str = Field(..., min_length=1)


class NoteResponse(BaseModel):
    title: str
    word_count: int
    preview: str


@app.post("/notes", response_model=NoteResponse)
def summarize_note(note: NoteRequest):
    words = note.text.split()
    return NoteResponse(
        title=note.title,
        word_count=len(words),
        preview=note.text[:60],
    )


# 4. Inspect model loaded at startup
@app.get("/model-info")
def model_info():
    model = app.state.model
    if model is None:
        raise HTTPException(status_code=503, detail=f"Model not found at {MODEL_PATH}")
    return {
        "model_loaded": True,
        "model_type": type(model).__name__,
        "n_features": len(model.feature_names_in_),
        "features": list(model.feature_names_in_),
    }
