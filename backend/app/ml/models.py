import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from .features import encode

TRAIN = 60
START = 90


def fit(x, name="Isolation Forest", seed=42):
    a = encode(x)
    model = {
        "Isolation Forest": IsolationForest(n_estimators=100, random_state=seed),
        "LOF": make_pipeline(
            StandardScaler(), LocalOutlierFactor(n_neighbors=15, novelty=True)
        ),
        "One-Class SVM": make_pipeline(StandardScaler(), OneClassSVM(nu=0.05)),
    }[name]
    return model.fit(a.values), a.columns.tolist()


def scores(bundle, x):
    model, cols = bundle
    return -model.score_samples(encode(x, cols).values)


def cutoff(values):
    return float(np.quantile(values, 0.95))
