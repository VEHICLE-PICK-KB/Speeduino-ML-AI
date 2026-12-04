from pathlib import Path
import pandas as pd
import matplotlib.pylab as plt

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data" / "csv"

windows = pd.read_csv(PROJECT_DIR / "data" / "keep_windows.csv") #Excluding the start and stop sequences.

sensor_columns = [
    "RPM", "rpm/s", "MAP", "AFR", "TPS", "IAT",
    "PW", "Advance", "Dwell", "Battery V", "Boost PSI", "DFCO"
] #Sensor columns kept for the further processing and filtering.
# Process each log using all selected windows defined for that file.
for log_name, log_windows in windows.groupby("log", sort=False):
    df = pd.read_csv(DATA_DIR / log_name)
    #Keep rows that are inside the time windows.
    b = pd.Series(False, index=df.index)
    for _, window in log_windows.iterrows():
        b = b | (
            (df["Time"] >= window["start_s"])
            & (df["Time"] <= window["end_s"])
        )
    #execution and cleaning of the unwanted low rpm rows determined in eda.
    cleaned = df[b].copy()
    b_running = cleaned["RPM"] > 600
    cleaned = cleaned[b_running].copy()

    #Segment the data based on time gaps more than 1 second
    dt = cleaned["Time"].diff()
    cleaned["segment_id"] = (dt > 1).cumsum()


    # Merge duplicate timestamps in each segment.
    # Average sensor values, keep DFCO active if any merged row has DFCO = 1.
    cleaned = (
    cleaned.groupby(["segment_id", "Time"], as_index=False)
    .agg({
        column: "max" if column == "DFCO" else "mean"
        for column in sensor_columns
    })
)
    # Recalculate RPM change per second from the cleaned measurements in each segment.
    groups = cleaned.groupby("segment_id")

    dt = groups["Time"].diff()
    rpm_change = groups["RPM"].diff()

    cleaned["rpm_rate"] = rpm_change / dt

    # Verify preprocessing structure before saving.
    #AI generated checks.
    if cleaned.empty:
        raise ValueError(f"{log_name}: no rows remain")

    inside_window = pd.Series(False, index=cleaned.index)
    for _, window in log_windows.iterrows():
        inside_window |= cleaned["Time"].between(
            window["start_s"], window["end_s"]
        )

    if not inside_window.all():
        raise ValueError(f"{log_name}: rows outside selected windows")

    if not (cleaned["RPM"] > 600).all():
        raise ValueError(f"{log_name}: invalid RPM values")

    if not cleaned["DFCO"].isin([0, 1]).all():
        raise ValueError(f"{log_name}: invalid or missing DFCO values")

    if cleaned[sensor_columns].isna().any().any():
        raise ValueError(f"{log_name}: missing sensor values")

    if cleaned[sensor_columns].isin([float("inf"), float("-inf")]).any().any():
        raise ValueError(f"{log_name}: infinite sensor values")
    # Require strictly increasing timestamps within each segment.
    dt_check = cleaned.groupby("segment_id")["Time"].diff()
    if (dt_check.dropna() <= 0).any():
        raise ValueError(f"{log_name}: time does not increase within segment")
    # Verify that segment boundaries match time gaps greater than one second.
    gap = cleaned["Time"].diff()
    segment_changed = cleaned["segment_id"].ne(cleaned["segment_id"].shift())
    if (segment_changed.ne(gap > 1) & gap.notna()).any():
        raise ValueError(f"{log_name}: incorrect segmentation")


    cleaned.to_csv(
        PROJECT_DIR / "data" / "processed" / log_name,
            index=False
        )
    print(f"Log: {log_name}")
    print(f"Rows before: {len(df)}")
    print(f"Rows after: {len(cleaned)}")
    print(f"Start(s): {cleaned['Time'].iloc[0]}")
    print(f"End(s): {cleaned['Time'].iloc[-1]}")
    print(cleaned.groupby("segment_id")["Time"].agg(["min", "max", "count"])) #First and last timestamp of each segment and number of rows in each segment.

# Plot the last processed log for a visual check.
cleaned.plot(
    x="Time",
    y=["RPM", "MAP", "Battery V"],
    subplots=True,
    figsize=(10, 7),
    title=log_name
)
plt.show()
