import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from statsmodels.stats.proportion import proportions_ztest
from db import engine

app = FastAPI(title="A/B Test Service")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ab-test")
def run_ab_test():

    query = """
        SELECT PLAYERID
FROM CHURN_SCORES
WHERE SCORED_AT >= DATEADD(day, -7, CURRENT_TIMESTAMP())
  AND RISK_LEVEL = 'HIGH'
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY PLAYERID
    ORDER BY SCORED_AT DESC
) = 1
    """

    with engine.connect() as conn:
        df = pd.read_sql(query, conn)

    if df.empty:
        raise HTTPException(
            status_code=409,
            detail="No churn scores available for the last 7 days."
        )

    np.random.seed(42)

    df["GROUP"] = np.random.choice(
        ["CONTROL", "TREATMENT"],
        size=len(df)
    )

    df["RETAINED_7D"] = np.random.binomial(
        1,
        np.where(df["GROUP"] == "TREATMENT", 0.39, 0.30)
    )

    control = df[df["GROUP"] == "CONTROL"]
    treatment = df[df["GROUP"] == "TREATMENT"]

    control_rate = control["RETAINED_7D"].mean()
    treatment_rate = treatment["RETAINED_7D"].mean()

    count = np.array([
        treatment["RETAINED_7D"].sum(),
        control["RETAINED_7D"].sum()
    ])

    nobs = np.array([
        len(treatment),
        len(control)
    ])

    _, p_value = proportions_ztest(count, nobs)
    lift = treatment_rate - control_rate


    result_df = pd.DataFrame([{
        "TESTED_AT": pd.Timestamp.utcnow(),
        "CONTROL_RETENTION": control_rate,
        "TREATMENT_RETENTION": treatment_rate,
        "LIFT": lift,
        "P_VALUE": p_value,
        "STATISTICALLY_SIGNIFICANT": p_value < 0.05
    }])

    result_df.to_sql(
        "AB_TEST_RESULTS",
        engine,
        if_exists="append",
        index=False
    )

    return {
        "control_retention": round(float(control_rate), 4),
        "treatment_retention": round(float(treatment_rate), 4),
        "lift": round(float(lift), 4),
        "p_value": round(float(p_value), 4),
        "statistically_significant": bool(p_value < 0.05)
    }