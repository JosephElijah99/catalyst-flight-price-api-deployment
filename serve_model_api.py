"""
This script is written essentially for model deployment.

"""

import os
import sys
from typing import Optional

import joblib
import pandas as pd
import requests
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_PATH = "flight_price_model2.pkl"
FEEDBACK_FILE = "incoming_feedback_data.csv"

if not os.path.exists(MODEL_PATH):
    sys.exit(
        f"'{MODEL_PATH}' not found in this folder.\n"
        "Run model.ipynb file first to train"
        "and save the model, then re-run this script"
    )

model = joblib.load(MODEL_PATH)

app = FastAPI(title = "Flight Price Prediction API!")

def get_inr_to_ngn_rate() -> float:
    """Fetch a live INR-NGN rate; fall back to a fixed rate if the request fails"""
    try:
        response = requests.get("https://open.er-api.com/v6/latest/INR", timeout=3)
        response.raise_for_status()
        return float(response.json()["rates"]["NGN"])
    except Exception as exc:
        print(f"Could not fetch live rate ({exc}); using fallback rate.")
        return 18.50 # The fallback conversion rate


class FlightInput(BaseModel):
    airline: str
    from_city: str
    to_city: str
    travel_class: str
    stop: str
    day_of_week: str
    dep_time_block: str
    arr_time_block: str
    duration_mins: float
    days_left: int
    actual_price: Optional[float] = None

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Flight Price Prediction API is running"}

@app.post("/predict")
def predict(data: FlightInput):
    input_dict = {
        "airline": [data.airline],
        "from": [data.from_city],
        "to": [data.to_city],
        "class": [data.travel_class],
        "stop": [data.stop],
        "day_of_week": [data.day_of_week],
        "dep_time_block": [data.dep_time_block],
        "arr_time_block": [data.arr_time_block],
        "duration_mins": [data.duration_mins],
        "days_left": [data.days_left],
    }
    
    df_input = pd.DataFrame(input_dict)

    try:
        predicted_inr = float(model.predict(df_input)[0])
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not score this input: {exc}")

    ngn_rate = get_inr_to_ngn_rate()
    predicted_ngn = round(predicted_inr * ngn_rate, 2)

    # Log the request into a csv
    log_dict = input_dict.copy()

    log_dict["predicted_price_inr"] = [predicted_inr]
    log_dict["exchange_rate"] = [ngn_rate]
    log_dict["predicted_price_ngn"] = [predicted_ngn]
    log_dict["actual_price"] = [data.actual_price]

    pd.DataFrame(log_dict).to_csv(
        FEEDBACK_FILE, mode="a",
        header=not os.path.exists(FEEDBACK_FILE), index=False,
    )

    return {
        "predicted_price_inr": f"{predicted_inr:,.2f} Indian Rupies",
        "exchange_rate_used": f"1 INR = {ngn_rate:.2f} NGN",
        "predicted_price_ngn": f"{predicted_ngn:,.2f} Naira",
        "status": "Logged successfully"
    }

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Loaded model from '{MODEL_PATH}'.")
    uvicorn.run(app, host="0.0.0.0", port=port)
