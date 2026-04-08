import pandas as pd
import matplotlib.pyplot as plt
import os
from agent import Household
from data_london import demand_data
from pv import pv_data, pv_cal, pv_setting
from prediction import prediction_data

household_id = "MAC001575"

hourly_data = demand_data(household_id)
pv_df = pv_data()
pred_df = prediction_data(household_id)

avg_demand = hourly_data["demand_kwh"].mean()
pv_area, pv_efficiency = pv_setting(avg_demand)

merge_data = pd.merge(hourly_data, pv_df[["DateTime", "glbl_irad_amt"]], on="DateTime", how="inner")

merge_data = pd.merge(
    merge_data,
    pred_df,
    on="DateTime",
    how="left"
)

merge_data["pv_kwh"] = merge_data["glbl_irad_amt"].apply(
    lambda x: pv_cal(glbl_irad_amt = x, pv_area = pv_area, pv_efficiency = pv_efficiency))

merge_data["future_demand_6h"] = (
    merge_data["pred_1h"] +
    merge_data["pred_2h"] +
    merge_data["pred_3h"] +
    merge_data["pred_4h"] +
    merge_data["pred_5h"] +
    merge_data["pred_6h"]
)

merge_data["pv_1h"] = merge_data["pv_kwh"].shift(-1)
merge_data["pv_2h"] = merge_data["pv_kwh"].shift(-2)
merge_data["pv_3h"] = merge_data["pv_kwh"].shift(-3)
merge_data["pv_4h"] = merge_data["pv_kwh"].shift(-4)
merge_data["pv_5h"] = merge_data["pv_kwh"].shift(-5)
merge_data["pv_6h"] = merge_data["pv_kwh"].shift(-6)

merge_data["future_pv_6h"] = (
    merge_data["pv_1h"] +
    merge_data["pv_2h"] +
    merge_data["pv_3h"] +
    merge_data["pv_4h"] +
    merge_data["pv_5h"] +
    merge_data["pv_6h"]
)

merge_data["future_energy_6h"] = (merge_data["future_demand_6h"] - merge_data["future_pv_6h"])

print(merge_data[[
    "DateTime",
    "demand_kwh",
    "pred_1h",
    "pred_6h",
    "future_demand_6h",
    "future_pv_6h",
    "future_energy_6h"
]].tail(20))

print("Rows with forecast:", merge_data["pred_1h"].notna().sum())

results = []

house = Household(h_id=1, avg_demand=avg_demand)

for _, row in merge_data.iterrows():
    demand = row["demand_kwh"]
    pv = row["pv_kwh"]
    t_h = 1.0

    future_energy_6h = row["future_energy_6h"]
    if pd.isna(future_energy_6h):
        future_energy_6h = None

    result = house.run_slot(
        demand=demand,
        pv=pv,
        t_h=t_h,
        future_energy_6h=future_energy_6h
    )

    result["DateTime"] = row["DateTime"]
    result["glbl_irad_amt"] = row["glbl_irad_amt"]
    result["pv_kwh"] = row["pv_kwh"]
    result["future_pv_6h"] = row["future_pv_6h"]
    result["future_energy_6h"] = row["future_energy_6h"]

    results.append(result)

results_df = pd.DataFrame(results)

print(results_df[["DateTime", "future_energy_6h", "reserve_soc"]].tail(30))
print("Average demand:", avg_demand)
print("PV area:", pv_area)
print("PV efficiency:", pv_efficiency)
print("Battery capacity:", house.battery.capacity_kwh)

results_df["DateTime"] = pd.to_datetime(results_df["DateTime"])
results_df = results_df.sort_values("DateTime")

plot_df = results_df.copy()

plot_folder = "plots"
os.makedirs(plot_folder, exist_ok=True)

# 1. Demand and PV
plt.figure(figsize=(16, 6))
plt.plot(plot_df["DateTime"], plot_df["demand"], label="Demand (kWh)", linewidth=1.5)
plt.plot(plot_df["DateTime"], plot_df["pv"], label="PV (kWh)", linewidth=0.8, alpha=0.6)

plt.xlabel("DateTime")
plt.ylabel("Energy (kWh)")
plt.title("Demand and PV")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(plot_folder, "01_demand_pv.png"))
plt.close()

# 2. Import and Export
plt.figure(figsize=(16, 6))
plt.plot(plot_df["DateTime"], plot_df["import_energy"], label="Import Energy (kWh)", linewidth=1.5)
plt.plot(plot_df["DateTime"], plot_df["export_energy"], label="Export Energy (kWh)", linewidth=0.8, alpha=0.6)

plt.xlabel("DateTime")
plt.ylabel("Energy (kWh)")
plt.title("Import and Export")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(plot_folder, "02_import_export.png"))
plt.close()

# 3. Battery Charge and Discharge
plt.figure(figsize=(16, 6))
plt.plot(plot_df["DateTime"], plot_df["battery_charged"], label="Battery Charged (kWh)", linewidth=1.5)
plt.plot(plot_df["DateTime"], plot_df["battery_discharged"], label="Battery Discharged (kWh)", linewidth=0.8, alpha=0.6)

plt.xlabel("DateTime")
plt.ylabel("Energy (kWh)")
plt.title("Battery Charge and Discharge")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(plot_folder, "03_battery_charge_discharge.png"))
plt.close()

# 4. SOC
plt.figure(figsize=(16, 6))
plt.plot(plot_df["DateTime"], plot_df["soc"], label="SOC", linewidth=1.5)

plt.xlabel("DateTime")
plt.ylabel("State of Charge")
plt.title("Battery SOC")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(plot_folder, "04_soc.png"))
plt.close()

# 5. Energy balance before and after battery
plt.figure(figsize=(16, 6))
plt.plot(plot_df["DateTime"], plot_df["energy_before"], label="Energy Before Battery (kWh)", linewidth=1.5)
plt.plot(plot_df["DateTime"], plot_df["energy_after"], label="Energy After Battery (kWh)", linewidth=0.8, alpha=0.6)

plt.xlabel("DateTime")
plt.ylabel("Energy (kWh)")
plt.title("Energy Balance Before and After Battery")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(plot_folder, "05_energy_before_after.png"))
plt.close()