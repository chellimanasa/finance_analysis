import os, tempfile
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp.name) / "test.db").as_posix()
from fastapi.testclient import TestClient
from app.main import app
from app.ml.features import features, summary
from app.ml.models import fit, scores
from app.ml.explain import explain
import numpy as np, pandas as pd
import pytest

demo = Path("datasets/demo.csv")


def test_history():
    df = pd.read_csv(demo)
    x = features(df)
    assert x.iloc[1]["Prior mean"] == df.amount.iloc[0]
    assert x.iloc[0]["Prior 7-day count"] == 0
    assert features(df.head(50)).equals(x.head(50))
    assert summary(df)["mean"] == round(df.amount.mean(), 2)


def test_shap():
    x = features(pd.read_csv(demo))
    model = fit(x[:60])
    sample = x[90:94]
    for e, v in zip(explain(model, sample), scores(model, sample)):
        assert e["base"] + sum(t["impact"] for t in e["factors"]) == pytest.approx(
            e["end"]
        )
        from sklearn.ensemble._iforest import _average_path_length

        assert 2 ** (e["end"] / _average_path_length([60])[0]) == pytest.approx(
            v, abs=1e-6
        )


def test_api(monkeypatch):
    monkeypatch.setattr("app.services.MODEL_DIR", Path(tmp.name) / "models")
    with TestClient(app) as c:
        assert c.get("/transactions").status_code in (401, 403)

        def signup(name):
            body = dict(
                name=name, email=name + "@example.org", password="test.pass.875"
            )
            assert c.post("/auth/register", json=body).status_code == 201
            del body["name"]
            token = c.post("/auth/login", json=body).json()["token"]
            c.headers["Authorization"] = "Bearer " + token

        signup("alpha")
        post = "/transactions/upload"
        assert (
            c.post(
                post, files={"file": ("bad.csv", demo.read_bytes() + b"bad,-1,x,x,x,x")}
            ).status_code
            == 422
        )
        assert not c.get("/transactions").json()
        assert (
            c.post(post, files={"file": ("demo.csv", demo.read_bytes())}).json()[
                "alerts"
            ]
            > 0
        )
        a = c.get("/ml/anomalies").json()[0]
        path = "/ml/explanation/" + str(a["id"])
        assert c.get(path).json()["factors"]
        review = dict(transaction_id=a["id"], verdict="Expected")
        assert c.post("/feedback", json=review).is_success
        assert c.post("/ml/detect").is_success
        assert len(c.get("/feedback/history").json()) == 1
        signup("beta")
        assert c.get(path).status_code == 404
        assert c.post("/feedback", json=review).status_code == 404
        assert c.delete("/transactions/" + str(a["id"])).status_code == 404
        body = dict(
            date="2026-01-01",
            merchant="Tea",
            category="Food",
            amount=20,
            payment="Cash",
        )
        url = "/transactions/" + str(c.post("/transactions", json=body).json()["id"])
        assert c.put(url, json=dict(body, amount=50)).is_success
        assert not c.get("/transactions?maximum=30").json()
        assert c.get("/transactions").json()[0]["unusual"] is None
        assert c.delete(url).is_success
        assert not c.get("/transactions").json()


def test_inputs():
    from app.schemas import Register, Entry
    from pydantic import ValidationError

    account = Register(
        name=" Test ", email="sample@example.org", password="  long password  "
    )
    assert account.password.get_secret_value() == "  long password  "
    assert account.name == "Test"
    with pytest.raises(ValidationError):
        Entry(
            date="2025-01-31",
            amount="-23",
            merchant="Cafe",
            category="Food",
            payment="Cash",
        )
