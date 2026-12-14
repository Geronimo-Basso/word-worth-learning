"""Local web app: one word in, a frequency verdict out."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pipeline import LookupError, lookup, reference

BASE_DIR = Path(__file__).resolve().parent
INDEX = BASE_DIR / "static" / "index.html"

class NoCacheStatic(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


app = FastAPI(title="Is this word worth learning?")
app.mount("/static", NoCacheStatic(directory=BASE_DIR / "static"), name="static")


class LookupRequest(BaseModel):
    word: str = Field(max_length=80)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(INDEX, headers={"Cache-Control": "no-cache"})


@app.get("/api/meta")
def meta() -> dict:
    return reference()


@app.post("/api/lookup")
def api_lookup(body: LookupRequest) -> dict:
    try:
        result = lookup(body.word)
    except LookupError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.to_dict()
