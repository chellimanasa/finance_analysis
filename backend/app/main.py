import csv, io, json, os, logging
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import date
from fastapi import FastAPI, HTTPException, Depends, UploadFile, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from .auth import current, router
from .database import (
    db,
    init,
    Session,
    Profile,
    Tx,
    Result,
    Explanation,
    Feedback,
    Evaluation,
    User,
)
from .schemas import Entry, Review
from .services import rebuild


@asynccontextmanager
async def lifespan(app):
    init()
    path = Path("../research/experiment_results/results.json")
    if path.exists():
        report = json.loads(path.read_text())
        with Session() as s:
            last = s.query(Evaluation).order_by(Evaluation.id.desc()).first()
            if not last or last.data != report:
                s.add(Evaluation(data=report))
                s.commit()
    yield


app = FastAPI(title="SpendLens", lifespan=lifespan)
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        os.getenv("FRONTEND_URL", "http://localhost:5173"),
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


def issue(e):
    err = e.errors()[0]
    return ".".join(map(str, err["loc"])) + " — " + err["msg"]


@app.exception_handler(RequestValidationError)
async def invalid(request, e):
    return JSONResponse({"detail": issue(e)}, 422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, e):
    logging.error("Database failure %s", type(e).__name__)
    return JSONResponse(
        {"detail": "Database operation failed. Check the connection and retry."}, 500
    )


def owned(s, u, id):
    t = s.query(Tx).filter_by(user_id=u.id, id=id).first()
    if not t:
        raise HTTPException(404, "Transaction not found")
    return t


def writer(u=Depends(current), s=Depends(db)):
    return s.query(User).filter_by(id=u.id).with_for_update().one()


@app.post("/transactions", status_code=201)
def create(body: Entry, u=Depends(writer), s=Depends(db)):
    t = Tx(user_id=u.id, **body.model_dump())
    s.add(t)
    rebuild(s, u.id)
    return {"id": t.id}


@app.put("/transactions/{id}")
def update(id: int, body: Entry, u=Depends(writer), s=Depends(db)):
    t = owned(s, u, id)
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    return rebuild(s, u.id)


@app.delete("/transactions/{id}")
def remove(id: int, u=Depends(writer), s=Depends(db)):
    s.delete(owned(s, u, id))
    return rebuild(s, u.id)


@app.get("/transactions/template")
def template(demo: bool = False):
    name = "demo.csv" if demo else "template.csv"
    return FileResponse("datasets/" + name, filename=name)


@app.post("/transactions/upload")
def upload(file: UploadFile, u=Depends(writer), s=Depends(db)):
    raw = file.file.read(2000001)
    if len(raw) > 2000000:
        raise HTTPException(413, "CSV exceeds 2 MB")
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
        fields = reader.fieldnames or []
        if (
            len(set(fields)) != len(fields)
            or not set(Entry.model_fields) - {"location"} <= set(fields)
            or set(fields) - set(Entry.model_fields)
        ):
            raise HTTPException(
                422,
                "Use the template columns date, amount, category, merchant, payment and optional location",
            )
        rows = []
        for i, row in enumerate(reader, 2):
            if i > 2001:
                raise HTTPException(422, "Maximum 2,000 records per import")
            if None in row:
                raise HTTPException(422, f"Extra column in row {i}")
            try:
                rows.append(Tx(user_id=u.id, **Entry.model_validate(row).model_dump()))
            except ValidationError as e:
                raise HTTPException(422, f"Row {i} — " + issue(e))
    except (UnicodeError, csv.Error):
        raise HTTPException(422, "Use a valid UTF-8 CSV")
    if not rows:
        raise HTTPException(422, "The CSV has no transactions")
    s.add_all(rows)
    return rebuild(s, u.id)


@app.get("/transactions")
def listing(
    start: date | None = None,
    end: date | None = None,
    category: str = "",
    q: str = "",
    minimum: float | None = Query(None, ge=0),
    maximum: float | None = Query(None, ge=0),
    u=Depends(current),
    s=Depends(db),
):
    query = s.query(Tx, Result).outerjoin(Result).filter(Tx.user_id == u.id)
    if start:
        query = query.filter(Tx.date >= start)
    if end:
        query = query.filter(Tx.date <= end)
    if category:
        query = query.filter(Tx.category == category)
    if minimum is not None:
        query = query.filter(Tx.amount >= minimum)
    if maximum is not None:
        query = query.filter(Tx.amount <= maximum)
    if q:
        query = query.filter(
            Tx.merchant.icontains(q, autoescape=True)
            | Tx.category.icontains(q, autoescape=True)
        )
    return [
        dict(
            id=t.id,
            **Entry.model_validate(t, from_attributes=True).model_dump(mode="json"),
            unusual=r.unusual if r else None,
            score=r.score if r else None,
            model=r.model if r else None,
            detected=r.detected if r else None,
        )
        for t, r in query.order_by(Tx.date.desc(), Tx.id.desc())
    ]


@app.get("/analytics/dashboard")
def dashboard(u=Depends(current), s=Depends(db)):
    p = s.get(Profile, u.id)
    return p.data if p else dict(count=0, alerts=0, minimum=90)


@app.get("/analytics/category-summary")
def categories(u=Depends(current), s=Depends(db)):
    return dashboard(u, s).get("categories", {})


@app.get("/analytics/monthly-trends")
def monthly(u=Depends(current), s=Depends(db)):
    return dashboard(u, s).get("monthly", {})


@app.post("/ml/train")
@app.post("/ml/detect")
def scan(u=Depends(writer), s=Depends(db)):
    return rebuild(s, u.id)


@app.get("/ml/anomalies")
def anomalies(u=Depends(current), s=Depends(db)):
    return [r for r in listing(minimum=None, maximum=None, u=u, s=s) if r["unusual"]]


@app.get("/ml/explanation/{transaction_id}")
def reason(transaction_id: int, u=Depends(current), s=Depends(db)):
    owned(s, u, transaction_id)
    record = s.get(Explanation, transaction_id)
    if not record:
        raise HTTPException(404, "No active alert for this transaction")
    return record.data


@app.get("/ml/model-comparison")
def research(u=Depends(current), s=Depends(db)):
    r = s.query(Evaluation).order_by(Evaluation.id.desc()).first()
    if not r:
        raise HTTPException(404, "Run evaluate.py and restart the server")
    return r.data


@app.post("/feedback")
def feedback(body: Review, u=Depends(current), s=Depends(db)):
    reason(body.transaction_id, u, s)
    s.add(Feedback(user_id=u.id, **body.model_dump()))
    s.commit()
    return {"saved": True}


@app.get("/feedback/history")
def reviews(u=Depends(current), s=Depends(db)):
    return s.query(Feedback).filter_by(user_id=u.id).order_by(Feedback.id.desc()).all()


# Mount last so API and documentation paths retain precedence.
from fastapi.staticfiles import StaticFiles

dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
