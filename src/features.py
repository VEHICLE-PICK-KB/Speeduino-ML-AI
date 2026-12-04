from pathlib import Path
from unittest import result

import numpy as np
import pandas as pd

from synthetic_updated_scenarios import read_tune_maps, search_advance

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic" / "map_scenarios_v3"
#Risk limits for this project for classes.
MIN_RISK_MAP = 130.0
RISK_AFR = 13.0
RISK_IAT = 50.0
RISK_ADVANCE_OFFSET = 2.0


def add_risk_labels(df, tune_maps):
    result = df.copy()

    # Find the reference advance at each row's RPM and MAP.
    map_advance = pd.Series(
        [
            search_advance(tune_maps, rpm, map_kpa)
            for rpm, map_kpa in zip(result["RPM"], result["MAP"])
        ],
        index=result.index,
    )
    # Check AFR, IAT and advance limits when MAP meets the load limit.
    loaded = result["MAP"] >= MIN_RISK_MAP

    # Keep the individual conditions for reviewing the results.
    result["risk_afr"] = loaded & (result["AFR"] >= RISK_AFR)
    result["risk_iat"] = loaded & (result["IAT"] >= RISK_IAT)
    result["risk_advance"] = loaded & (
        result["Advance"] - map_advance >= RISK_ADVANCE_OFFSET - 1e-6 # 1e-6 present small error margim.
    )
    # Set the risk label to 1 if any risk condition is true, else 0.
    result["risk_label"] = (
        result["risk_afr"]
        | result["risk_iat"]
        | result["risk_advance"]
    ).astype(int)

    # Fuel-cut rows receive no target class.
    eligible = (result["DFCO"] == 0) & (result["PW"] > 0)
    result["risk_label"] = result["risk_label"].astype("Int64")
    result.loc[~eligible, "risk_label"] = pd.NA

    return result
#Features that will be used to compare the models performance againts raw values.
def add_temporal_features(df):
    result = df.copy()

    group_columns = ["source_log", "variant_id", "segment_id"]
    result = result.sort_values(
        group_columns + ["Time"], kind="stable"
    ).reset_index(drop=True)
    
    #Fixed small data leak.
    # Calculate time steps within each group.
    # Restart history when the source event or split changes.
    # Keep separate background periods apart as well.
    history_columns = group_columns + ["source_event", "split"]

    new_period = result[history_columns].ne(
        result[history_columns].shift()
    ).any(axis=1)

    history_period = new_period.cumsum()
    groups = result.groupby(history_period, sort=False)


    dt = groups["Time"].diff()
    valid_dt = dt.where(dt > 1e-6)

    # Change per second within each variant and segment.
    result["afr_rate"] = groups["AFR"].diff() / valid_dt
    result["map_rate"] = groups["MAP"].diff() / valid_dt

    # Use the current observation and four previous observations.
    result["afr_mean_5"] = groups["AFR"].transform(
        lambda values: values.rolling(5, min_periods=2).mean()
    )
    result["afr_std_5"] = groups["AFR"].transform(
        lambda values: values.rolling(5, min_periods=2).std()
    )

    return result

#Start reading synthetic data
def load_synthetic_data(tune_maps):
    folders = [
        (SYNTHETIC_DIR, "development"),
        (DATA_DIR / "synthetic" / "map_scenarios_test", "test"),
    ]
    frames = []

    for folder, expected_split in folders:
        files = [
            path for path in sorted(folder.glob("*.csv"))
            if path.name != "Run_output.csv"
        ]

        if not files:
            raise ValueError(f"No synthetic variants found in {folder}")

        for path in files:
            df = pd.read_csv(path)

            if not df["split"].eq(expected_split).all():
                raise ValueError(f"Incorrect split in {path.name}")

            df = add_risk_labels(df, tune_maps)
            frames.append(df)

    return pd.concat(frames, ignore_index=True)


# Load all processed original logs and the pull window definitions.
def load_original_data(tune_maps):
    windows = pd.read_csv(DATA_DIR / "pull_windows.csv")
    frames = []

    for path in sorted((DATA_DIR / "processed").glob("*.csv")):
        df = pd.read_csv(path)

        required = {
            "Time", "segment_id", "RPM", "MAP", "AFR",
            "IAT", "Advance", "DFCO", "PW"
        }
        if not required.issubset(df.columns):
            continue

        # Store the source file and mark rows as original development data.
        # Use background as the default event.
        df["source_log"] = path.name
        df["variant_id"] = f"original_{path.stem}"
        df["source_event"] = "background"
        df["split"] = "development"
        df["data_origin"] = "original"
        #Fetch each logs's pull boundaries.
        log_windows = windows[windows["log"] == path.name]

        for _, window in log_windows.iterrows():
            selected = (
                (df["segment_id"] == window["segment_id"])
                & df["Time"].between(
                    window["start_s"], window["end_s"]
                )
            )
            # Set the event ID (pull 1, 2 etc.) and split (Development, test) for rows inside the pull window.
            df.loc[selected, "source_event"] = window["event_id"]
            df.loc[selected, "split"] = window["split"]

        #Special condition to add more data to test cases, to get more balance.
        if path.name == "final_log.csv":
            df["split"] = "test"   
        # Add risk labels and collect the log for combining.
        df = add_risk_labels(df, tune_maps)
        frames.append(df)

    if not frames:
        raise ValueError("No processed original logs found")
    #Combine all logs into one array.
    return pd.concat(frames, ignore_index=True)

#Split the data accordinly for the model. First for test and development. 
def split_data(model_data):
    development = model_data[
        model_data["split"] == "development"
    ].copy()

    test = model_data[
        model_data["split"] == "test"
    ].copy()
    # Use pull_5 for validation and the remaining development rows for training.
    validation_group = "night.csv::pull_5"

    validation = development[
        development["group_id"] == validation_group
    ].copy()

    train = development[
        development["group_id"] != validation_group
    ].copy()
    # Check that training and validation contain both classes and share no source events.
    #AI generated checks
    if train.empty or validation.empty:
        raise ValueError("Training or validation data is empty")

    if train["risk_label"].nunique() != 2:
        raise ValueError("Training data must contain both classes")

    if validation["risk_label"].nunique() != 2:
        raise ValueError("Validation data must contain both classes")

    if set(train["group_id"]) & set(validation["group_id"]):
        raise ValueError("A source event entered both datasets")

    return train, validation, test
    #Return three arrays for the model use.



def main():
    tune_maps = read_tune_maps(
        DATA_DIR / "calibration_maps" / "CurrentTune.msq"
    )
    # Load and combine original and synthetic data, then calculate temporal features.
    synthetic = load_synthetic_data(tune_maps)
    synthetic["data_origin"] = "synthetic"

    original = load_original_data(tune_maps)

    df = pd.concat([original, synthetic], ignore_index=True)
    df = add_temporal_features(df)

    # Keep each source event together when splitting the data.
    df["group_id"] = df["source_log"] + "::" + df["source_event"]

    raw_features = ["RPM", "MAP", "AFR", "IAT", "Advance"]
    temporal_features = [
        "afr_rate", "map_rate", "afr_mean_5", "afr_std_5"
    ]

    # Remove rows with missing labels or features so both comparisons use the same rows.
    model_data = df.dropna(
        subset=["risk_label"] + raw_features + temporal_features
    ).copy()

    # Count rows in each class and calculate their percentages.
    model_data["risk_label"] = model_data["risk_label"].astype(int)

    counts = model_data["risk_label"].value_counts().sort_index()
    percentages = (
        model_data["risk_label"]
        .value_counts(normalize=True)
        .sort_index()
        .mul(100)
    )
    # Print class counts and percentages, then split the data.
    print(f"Rows for modeling: {len(model_data)}")
    print(pd.DataFrame({
        "rows": counts,
        "percent": percentages.round(2),
    }))

    train, validation, test = split_data(model_data)
    # Print the total rows and class counts for each dataset.
    for name, data in [
        ("Training", train),
        ("Validation", validation),
        ("Test", test),
    ]:
        counts = (
            data["risk_label"]
            .value_counts()
            .reindex([0, 1], fill_value=0) #Show both classes, even if they have 0 rows.
        )

        print(
            f"{name}: {len(data)} rows, "
            f"class 0: {counts[0]}, class 1: {counts[1]}"
        )









if __name__ == "__main__":
    main()

