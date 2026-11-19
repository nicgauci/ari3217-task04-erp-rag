"""HTTP interface around the unchanged baseline; no LLM is used."""
import hashlib
import json
import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import yaml
from fastapi import FastAPI
from pydantic import BaseModel, Field

from .baseline import build_pipeline


def requested_field(question):
    """Accept only question forms the supplied reader can handle."""
    q = question.lower()
    if re.search(r"units of .+? were in stock", question):
        return "units_in_stock"
    if "total" in q:
        return "total"
    if "contact" in q:
        return "contact"
    if any(word in q for word in ("shipper", "shipping company", "carrier", "delivered")):
        return "shipper"
    return None


def respond(pipeline, question, field=None):
    # Counting is outside this reader's capability. Do not pretend a top-k
    # result is a complete aggregate answer.
    if re.search(r"\bhow many orders\b", question, re.IGNORECASE):
        return {"answer": None, "citation": None, "refused": True,
                "reason": "Counting orders requires the full structured table."}
    field = field or requested_field(question)
    if field is None:
        return {"answer": None, "citation": None, "refused": True,
                "reason": "This baseline reader does not support the requested field."}
    if field == "units_in_stock":
        # The original reader expects this exact template; avoid its regex
        # exception and avoid substituting another product/month when absent.
        product = re.search(r"units of (.+?) were in stock", question)
        _, month, _ = pipeline.understand(question)
        if product is None or month is None:
            return {"answer": None, "citation": None, "refused": True,
                    "reason": "Use a product name and YYYY-MM stock month."}
        rows = pipeline.stock
        known = rows[(rows.month == month) & (rows["product"] == product.group(1))]
        if known.empty:
            return {"answer": None, "citation": None, "refused": True,
                    "reason": "The reports do not provide that product-month quantity; missing is not zero."}
    retriever = pipeline.retrievers["BM25 + id/month filter + type routing"]
    value, citation = pipeline.answer(question, field, retriever)
    return {"answer": value, "citation": citation if value is not None else None,
            "refused": value is None,
            "reason": "Requested field not found in the first retrieved document." if value is None else None}


@asynccontextmanager
async def lifespan(app):
    project = Path(os.environ.get("ERP_PROJECT", ".")).resolve()
    data = Path(os.environ.get("ERP_DATA", str(project / "data")))
    settings = yaml.safe_load((project / "config/config.yaml").read_text())
    pipeline = build_pipeline(settings, data)
    # Label this in-memory build by method, config and extracted document text.
    digest = hashlib.sha256(Path(__file__).with_name("baseline.py").read_bytes())
    digest.update(json.dumps(settings, sort_keys=True).encode())
    for row in pipeline.docs.itertuples():
        digest.update(json.dumps([row.doc_id, row.text], ensure_ascii=False).encode())
    app.state.pipeline = pipeline
    app.state.model_version = digest.hexdigest()
    yield


app = FastAPI(title="Task 04 document assistant", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    field: Literal["total", "contact", "shipper", "units_in_stock"] | None = None


@app.get("/health")
def health():
    return {"status": "ready", "model_version": app.state.model_version}


@app.post("/ask")
def ask(request: AskRequest):
    return {**respond(app.state.pipeline, request.question, request.field),
            "model_version": app.state.model_version}
