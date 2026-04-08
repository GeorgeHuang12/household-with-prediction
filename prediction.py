from pathlib import Path
import sys
import pandas as pd
from tensorflow.keras.models import load_model

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR.parent / "Jake"

sys.path.append(str(MODEL_DIR))
import Helper_functions

horizon = 6
window_size = 24
target_col = "kwh"

feature_cols = [
    "kwh",
    "hour_sin", "hour_cos",
    "year_sin", "year_cos",
    "dow_sin", "dow_cos",
    "weekend", "temperature", "humidity"
]


def prediction_data(household_id: str) -> pd.DataFrame:
    data_path = MODEL_DIR / "selected_100_normalised_ph.parquet"
    max_min_path = MODEL_DIR / "global_weather_scaler.csv"
    local_kwh_scaling = MODEL_DIR / "local_kwh_scaler.csv"
    model_path = MODEL_DIR / "CNN_LSTM.keras"

    df, local_kwh_scaler_df, _, _, _, _ = Helper_functions.load_data(
        data_path,
        max_min_path,
        local_kwh_scaling
    )

    model = load_model(model_path)

    kwh_min, kwh_max = Helper_functions.extract_kwh(local_kwh_scaler_df, household_id)

    house_df = df[df["LCLid"] == household_id].copy().sort_values("DateTime")
    test_df = house_df[house_df["split"] == "test"].copy()

    test_df["DateTime"] = pd.to_datetime(test_df["DateTime"], errors="coerce")
    test_df = test_df.dropna(subset=["DateTime"]).reset_index(drop=True)

    x_test, y_test = Helper_functions.make_xy(
        test_df[feature_cols],
        window_size=window_size,
        target_col=target_col,
        horizon=horizon
    )

    pred_scaled = model.predict(x_test, verbose=0)

    metrics, y_raw, pred_raw = Helper_functions.evaluate_predictions_multistep(
        y_scaled=y_test,
        pred_scaled=pred_scaled,
        min_val=float(kwh_min),
        max_val=float(kwh_max)
    )

    pred_times = test_df["DateTime"].iloc[window_size: window_size + len(pred_raw)].reset_index(drop=True)

    pred_df = pd.DataFrame({
        "DateTime": pred_times,
        "house_id": household_id,
        "pred_1h": pred_raw[:, 0],
        "pred_2h": pred_raw[:, 1],
        "pred_3h": pred_raw[:, 2],
        "pred_4h": pred_raw[:, 3],
        "pred_5h": pred_raw[:, 4],
        "pred_6h": pred_raw[:, 5],
    })

    return pred_df