from pathlib import Path

MODEL_DIR = Path("saved_models")
import logging
import pandas as pd, joblib
from sqlalchemy import delete
from .database import Tx, Profile, Result, Explanation
from .ml.features import features, summary
from .ml.models import fit, scores, cutoff, TRAIN, START
from .ml.explain import explain


def history(s, uid):
    return s.query(Tx).filter_by(user_id=uid).order_by(Tx.date, Tx.id).all()


def rebuild(s, uid):
    s.flush()
    items = history(s, uid)
    ids = s.query(Tx.id).filter_by(user_id=uid).statement
    for table in [Explanation, Result]:
        s.execute(delete(table).where(table.transaction_id.in_(ids)))
    df = pd.DataFrame(
        [dict(date=t.date, amount=float(t.amount), category=t.category) for t in items]
    )
    data = summary(df)
    data.update(count=len(items), minimum=START, alerts=0)
    if len(items) >= START:
        x = features(df)
        model = fit(x.iloc[:TRAIN])
        threshold = cutoff(scores(model, x.iloc[TRAIN:START]))
        data["threshold"] = threshold
        if len(items) > START:
            test = x.iloc[START:]
            values = scores(model, test)
            unusual = values > threshold
            data["alerts"] = int(unusual.sum())
            reasons = iter(explain(model, test[unusual]))
            for tx, value, flag, ratio in zip(
                items[START:], values, unusual, test["Category ratio"]
            ):
                s.add(
                    Result(
                        transaction_id=tx.id,
                        score=float(value),
                        unusual=bool(flag),
                        model="Isolation Forest · seed 42",
                    )
                )
                if flag:
                    s.add(Explanation(transaction_id=tx.id, data=next(reasons)))
            data["deviations"] = sorted(
                [
                    dict(id=t.id, merchant=t.merchant, ratio=round(r, 2))
                    for t, r in zip(items[START:], test["Category ratio"])
                ],
                key=lambda d: abs(d["ratio"] - 1),
                reverse=True,
            )[:5]
        # Export for offline inspection only. Never load an untrusted pickle.
        folder = MODEL_DIR
        folder.mkdir(exist_ok=True)
        joblib.dump((model, threshold), folder / f"{uid}.joblib", compress=3)
    else:
        (MODEL_DIR / f"{uid}.joblib").unlink(missing_ok=True)
    s.merge(Profile(user_id=uid, data=data))
    s.commit()
    logging.getLogger("uvicorn.error").info("Spending profile refreshed")
    return data
