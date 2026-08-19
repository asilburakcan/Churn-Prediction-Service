import numpy as np
import pandas as pd
import lightgbm as lgb
from fastapi import FastAPI, HTTPException
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from db import engine

app = FastAPI(title="Churn Prediction Service")

with engine.connect() as conn:
    df = pd.read_sql("SELECT * FROM ONLINE_GAMING", conn)

df.columns = [col.upper() for col in df.columns]

df["PROXY_CHURNSTATUS"] = (
    df["ENGAGEMENTLEVEL"].str.strip() == "Low"
).astype(int)

X = df.drop(
    columns=["PLAYERID", "PROXY_CHURNSTATUS", "ENGAGEMENTLEVEL"]
)

y = df["PROXY_CHURNSTATUS"]

categorical_columns = [
    "GENDER", "LOCATION", "GAMEGENRE", "GAMEDIFFICULTY"
]

for col in categorical_columns:
    X[col] = X[col].astype("category")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

model = lgb.LGBMClassifier(
    random_state=42,
    verbose=-1
)

model.fit(X_train, y_train)

test_probability = model.predict_proba(X_test)[:, 1]
auc = roc_auc_score(y_test, test_probability)

print(f"Model ROC-AUC: {auc:.4f}")

all_probability = model.predict_proba(X)[:, 1]

score_df = pd.DataFrame({
    "PLAYERID": df["PLAYERID"],
    "CHURN_PROBABILITY": all_probability,
    "RISK_LEVEL": np.where(all_probability >= 0.80, "HIGH", "LOW"),
    "SCORED_AT": pd.Timestamp.utcnow()
})

score_df.to_sql(
    "CHURN_SCORES",
    engine,
    if_exists="append",
    index=False
)

print(f"Saved {len(score_df)} churn scores to CHURN_SCORES")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/churn/{player_id}")
def get_churn(player_id: int):

    query = """
        SELECT PLAYERID, CHURN_PROBABILITY, RISK_LEVEL
        FROM CHURN_SCORES
        WHERE PLAYERID = %(player_id)s
        ORDER BY SCORED_AT DESC
        LIMIT 1
    """

    with engine.connect() as conn:
        result = pd.read_sql(
            query,
            conn,
            params={"player_id": player_id}
        )

    result.columns = [col.upper() for col in result.columns]

    if result.empty:
        raise HTTPException(
            status_code=404,
            detail="Player churn score not found"
        )

    row = result.iloc[0]

    return {
        "player_id": int(row["PLAYERID"]),
        "churn_probability": round(float(row["CHURN_PROBABILITY"]), 2),
        "risk_level": row["RISK_LEVEL"]
    }