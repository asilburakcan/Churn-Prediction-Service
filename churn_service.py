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

X = df.drop(columns=["PLAYERID","PROXY_CHURNSTATUS","ENGAGEMENTLEVEL"])
y = df["PROXY_CHURNSTATUS"]

categorical_columns = [
    "GENDER", "LOCATION", "GAMEGENRE", "GAMEDIFFICULTY"
]

for col in categorical_columns:
    X[col] = X[col].astype("category")


X_train, X_test, y_train, y_test = train_test_split(X, y,test_size=0.20,random_state=42,stratify=y)

model = lgb.LGBMClassifier(random_state=42, verbose=-1)
model.fit(X_train, y_train)

test_probability = model.predict_proba(X_test)[:, 1]
auc = roc_auc_score(y_test, test_probability)

print(f"Model ROC-AUC: {auc:.4f}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/churn/{player_id}")
def get_churn(player_id: int):
    player = df[df["PLAYERID"] == player_id]

    if player.empty:
        raise HTTPException(status_code=404, detail="Player not found")

    features = player[X.columns].copy()

    for col in categorical_columns:
        features[col] = features[col].astype(X[col].dtype)

    probability = model.predict_proba(features)[0, 1]

    return {
        "player_id": player_id,
        "churn_probability": round(float(probability), 2),
        "risk_level": "HIGH" if probability >= 0.80 else "LOW"
    }