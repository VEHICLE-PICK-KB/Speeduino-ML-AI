from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
#For reading engine maps from xml, to make realistic synthetic scenarios
import xml.etree.ElementTree as ET
import numpy as np


#AI generated function for opening the tuning maps.
# Read the tuning file and get the root element of its XML structure.
def read_tune_maps(msq_path):
    root = ET.parse(msq_path).getroot()

    # Collect constant elements by name for direct lookup.
    constants = {
        item.attrib["name"]: item
        for item in root.findall(".//{*}constant")
    }
    # Convert the named constant's text to a NumPy array of numbers.
    def read_values(name):
        return np.array(
            constants[name].text.split(),
            dtype=float
        )
    # Read the RPM and MAP axes.
    rpm_bins = read_values("rpmBins2")
    map_bins = read_values("mapBins1")

    # Reshape ignition advance values into MAP rows and RPM columns.
    advance_table = read_values("advTable1").reshape(
        len(map_bins), len(rpm_bins)
    )
    # Return ignition map data and the IAT retard curve.
    return {
        "rpm_bins": rpm_bins,
        "map_bins": map_bins,
        "advance_table": advance_table,
        "iat_bins": read_values("iatRetBins"),
        "iat_retard": read_values("iatRetRates"),
    }

#AI generated function for combining RPM-MAP with advance
def search_advance(tune_maps, rpm, map_kpa):
    rpm_bins = tune_maps["rpm_bins"]
    map_bins = tune_maps["map_bins"]
    advance_table = tune_maps["advance_table"]

    # Interpolate along RPM on each MAP row.
    advance_by_map = np.array([
        np.interp(rpm, rpm_bins, row)
        for row in advance_table
    ])

    # Interpolate between MAP rows.
    return float(
        np.interp(map_kpa, map_bins, advance_by_map)
    )
#AI generated function to get iat_retard.
def lookup_iat_retard(tune_maps, iat):
    return float(
        np.interp(
            iat,
            tune_maps["iat_bins"],
            tune_maps["iat_retard"]
        )
    )
#AI generated fuction
#This function adjusts timing in synthetic data automatically to hold a realistic baseline according to other changes that have already been injected to the changed data.
#Advance fault will be added separately.
def adjust_advance_to_maps(original, changed, tune_maps):
    result = changed.copy()
    advances = []

    for old, new in zip(
        # Compare corresponding rows in the original and modified pull.
        original.itertuples(index=False),
        changed.itertuples(index=False)
    ):
        # Calculate the change in advance caused by the modified RPM and MAP.
        map_change = (
            search_advance(tune_maps, new.RPM, new.MAP) - search_advance(tune_maps, old.RPM, old.MAP)
        )
        # Calculate the change in IAT-based ignition retard. Note: retard is added, so retard by 2deg means -2deg.
        retard_change = (
            lookup_iat_retard(tune_maps, new.IAT) - lookup_iat_retard(tune_maps, old.IAT)
        )

        advances.append(old.Advance + map_change - retard_change)

    result["Advance"] = advances
    return result

#AI generated function for the rpm and map manipulation for synthetic data.
def change_operating_profile(variant, rpm_change, map_change, tune_maps):
    # Copy so the original pull stays unchanged.
    changed = variant.copy()

    # Gradually increase the modification from 0 to 1
    # when MAP > MIN_MAP and TPS >= MIN_TPS.
    weight = get_change_weight(variant, RAMP_SECONDS)



    # Do not modify operating conditions during deceleration fuel cut.
    # PW = 0 may also indicate another injection interruption, but it should be cleaned already from the data.
    if "DFCO" in variant:
        weight = weight.where(variant["DFCO"] == 0, 0.0)
    if "PW" in variant:
        weight = weight.where(variant["PW"] > 0, 0.0)


    # Use the overlapping range of the recorded pull and ignition map.
    # This avoids creating values outside either range.
    rpm_min = max(variant["RPM"].min(), tune_maps["rpm_bins"].min())
    rpm_max = min(variant["RPM"].max(), tune_maps["rpm_bins"].max())
    map_min = max(variant["MAP"].min(), tune_maps["map_bins"].min())
    map_max = min(variant["MAP"].max(), tune_maps["map_bins"].max())


    # Only modify rows already inside those ranges.
    # Other recorded values remain unchanged.
    supported = (
        variant["RPM"].between(rpm_min, rpm_max)
        & variant["MAP"].between(map_min, map_max)
    )
    weight = weight.where(supported, 0.0)

    # Limit the requested RPM offset separately for each row.
    # ex. an offset of -300 cannot push RPM below rpm_min, so we stay in the shared area.
    rpm_delta = np.clip(
        rpm_change, rpm_min - variant["RPM"], rpm_max - variant["RPM"]
    )
    # Apply the ramp and temporarily handle only the offset's magnitude.
    # The requested direction (+/-) is restored after smoothing.
    magnitude = np.abs(weight * rpm_delta).to_numpy()

    # Between consecutive rows, allow the RPM offset to change by at most
    # 35% of the recorded RPM change. This is by choice.
    # It preserves the direction of each recorded RPM rise or fall.
    budget = np.abs(np.diff(variant["RPM"])) * 0.35
    # Duplicate timestamps cannot support a change in the RPM offset.
    budget[np.diff(variant["Time"]) <= 0] = 0.0

    # Next two loops define the smoothness of modified offset either before applying or before removal to 
    # avoid artificial jumps or drops in rpm for example when lifting throttle.
    # Forward pass: limit how quickly the offset magnitude can grow. 
    for i in range(1, len(magnitude)):
        magnitude[i] = min(magnitude[i], magnitude[i - 1] + budget[i - 1])

    # Backward pass: also make the offset approach zero gradually
    # before a row where modifications are disabled.
    for i in range(len(magnitude) - 2, -1, -1):
        magnitude[i] = min(magnitude[i], magnitude[i + 1] + budget[i])
    # Restore the requested direction and apply the RPM offset.
    changed["RPM"] += np.sign(rpm_change) * magnitude
    # Limit the MAP offset to the same recorded/map-supported range.
    # MAP uses the existing time ramp, but not the RPM-specific smoothing.
    map_delta = np.clip(
        map_change, map_min - variant["MAP"], map_max - variant["MAP"]
    )
    changed["MAP"] += weight * map_delta

    return changed


#For time variation.
# Scale the pull duration.
def stretch_pull(base_pull, time_scale):
    variant = base_pull.copy()

    elapsed = variant["Time"] - variant["Time"].iloc[0]
    variant["Time"] = elapsed * time_scale

    # Recalculate RPM rate within each segment using the scaled timestamps.
    groups = variant.groupby("segment_id")
    variant["rpm_rate"] = (
        groups["RPM"].diff() / groups["Time"].diff()
    )

    variant["time_scale"] = time_scale

    return variant

#AI generated function
def get_change_weight(variant, ramp_seconds):
    # Apply changes only when both conditions are true.
    loaded = (
        (variant["MAP"] > MIN_MAP)
        & (variant["TPS"] >= MIN_TPS)
    )

    # Exclude fuel-cut rows from the modification conditions.
    if "DFCO" in variant:
        loaded &= variant["DFCO"] == 0
    if "PW" in variant:
        loaded &= variant["PW"] > 0


    # Restart the ramp when the condition or segment changes.
    new_period = (
        loaded.ne(loaded.shift())
        | variant["segment_id"].ne(variant["segment_id"].shift())
    )
    # Identify each period and calculate elapsed time from its start.
    period_id = new_period.cumsum()
    start_time = variant["Time"].groupby(period_id).transform("first")
    elapsed = variant["Time"] - start_time

    weight = (elapsed / ramp_seconds).clip(0, 1)

    # Remove the added change outside the selected conditions (ex. coasting).
    return weight.where(loaded, 0.0)


def change_afr(variant, weight, increase):
    changed = variant.copy() #Copy each variant change as a separate log first.
    changed["AFR"] = changed["AFR"] + weight * increase
    return changed

#AI generated function
def change_iat(variant, increase, rise_seconds, fall_seconds):
    changed = variant.copy()
    # Identify load rows and calculate time steps in each segment.
    loaded = (changed["MAP"] > MIN_MAP) & (changed["TPS"] >= MIN_TPS)
    dt = changed.groupby("segment_id")["Time"].diff().fillna(0)
    # Change initialization
    level = 0.0
    previous_segment = None
    additions = []
    # Go through all rows and reset between segment changes.
    for segment, seconds, active in zip(changed["segment_id"], dt, loaded):
        if segment != previous_segment:
            level = 0.0
        # Increase the level under load and decrease it outside load.
        if active:
            level = min(1.0, level + seconds / rise_seconds)
        else:
            level = max(0.0, level - seconds / fall_seconds)

        additions.append(level * increase)
        previous_segment = segment

    changed["IAT"] = changed["IAT"] + pd.Series(additions, index=changed.index)

    return changed
# AI generated function
# Advance fault is scaled with other changes during the same time.
def change_advance(variant, increase):
    changed = variant.copy()
    # Fade the advance increase in and out near the RPM limits.
    rpm_lower = ((changed["RPM"] - ADVANCE_RPM_MIN) / ADVANCE_RPM_BLEND).clip(0, 1)
    rpm_upper = ((ADVANCE_RPM_MAX - changed["RPM"]) / ADVANCE_RPM_BLEND).clip(0, 1)
    rpm_weight = pd.concat([rpm_lower, rpm_upper], axis=1).min(axis=1)
    # Fade the advance increase in and out near the MAP limits.
    map_lower = ((changed["MAP"] - ADVANCE_MAP_MIN) / ADVANCE_MAP_BLEND).clip(0, 1)
    map_upper = ((ADVANCE_MAP_MAX - changed["MAP"]) / ADVANCE_MAP_BLEND).clip(0, 1)
    map_weight = pd.concat([map_lower, map_upper], axis=1).min(axis=1)
    # Combine RPM and MAP weights with the time ramp and fuel-cut restrictions.
    weight = (
    rpm_weight
    * map_weight
    * get_change_weight(changed, RAMP_SECONDS)
    )

    if "DFCO" in changed:
        weight = weight.where(changed["DFCO"] == 0, 0.0)
    if "PW" in changed:
        weight = weight.where(changed["PW"] > 0, 0.0)

    changed["Advance"] = changed["Advance"] + weight * increase

    return changed

#This function is AI generated for checking the integrity of all generated data. 
def validate_variant(base_pull, variant, time_scale, afr, iat, advance,
    window, profile_base, tune_maps):
    tolerance = 1e-6

    if len(variant) != len(base_pull):
        raise ValueError("The number of rows changed")

    if not variant.index.equals(base_pull.index):
        raise ValueError("The row index or order changed")

    if time_scale <= 0:
        raise ValueError("Time scale must be positive")

    columns = ["Time", "segment_id", "RPM", "MAP", "TPS", "AFR", "IAT", "Advance", "rpm_rate"]

    if not set(columns).issubset(variant.columns):
        raise ValueError("Required columns are missing")

    sensor_columns = ["Time", "segment_id", "RPM", "MAP", "TPS", "AFR", "IAT", "Advance"]

    if variant[sensor_columns].isna().any().any():
        raise ValueError("Sensor values are missing")

    if variant[columns].isin([float("inf"), float("-inf")]).any().any():
        raise ValueError("Infinite values found")

    expected_time = (base_pull["Time"] - base_pull["Time"].iloc[0]) * time_scale

    if ((variant["Time"] - expected_time).abs() > tolerance).any():
        raise ValueError("Incorrect time transformation")

    groups = variant.groupby("segment_id")
    dt = groups["Time"].diff()

    if (dt.dropna() < 0).any():
        raise ValueError("Time moves backwards within a segment")

    allowed_changes = ["Time", "RPM", "MAP", "AFR", "IAT", "Advance", "rpm_rate", "rpm/s"]

    for column in base_pull.columns:
        if column not in allowed_changes:
            if not variant[column].equals(base_pull[column]):
                raise ValueError(f"Unexpected change in {column}")

    for column, increase in zip(["AFR", "IAT"], [afr, iat]):
        difference = variant[column] - profile_base[column]
        lower = min(0.0, increase) - tolerance
        upper = max(0.0, increase) + tolerance

        if ((difference < lower) | (difference > upper)).any():
            raise ValueError(f"{column} change exceeds its configured limits")

    # Expected advance after map/IAT corrections, without the timing fault.
    reference = adjust_advance_to_maps(
        profile_base, variant, tune_maps
)

    difference = variant["Advance"] - reference["Advance"]
    lower = min(0.0, advance) - tolerance
    upper = max(0.0, advance) + tolerance

    if ((difference < lower) | (difference > upper)).any():
        raise ValueError("Advance fault exceeds its configured limits")

    expected_rate = groups["RPM"].diff() / dt.where(dt > tolerance)

    if not variant["rpm_rate"].isna().equals(expected_rate.isna()):
        raise ValueError("Missing RPM rates are not at segment starts")

    rate_error = (variant["rpm_rate"] - expected_rate).abs()

    if (rate_error.dropna() > tolerance).any():
        raise ValueError("Incorrect RPM rate")

    if window["split"] != GENERATION_SPLIT:
        raise ValueError("Event split does not match generation mode")

    if (variant["split"] != window["split"]).any():
        raise ValueError("Incorrect split information")

    if (variant["source_event"] != window["event_id"]).any():
        raise ValueError("Incorrect source event")

    if (variant["source_log"] != window["log"]).any():
        raise ValueError("Incorrect source log")



PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"

# Parameters for generating synthetic data
TIME_SCALES = [0.80, 0.90, 1.05, 1.10, 1.15] # Factors from the supplied synthetic.py.
RAMP_SECONDS = 1.0 #Defines the change speed towards the maximum change.
#For defining when or if the change should be injected. 
MIN_MAP = 40.0 
MIN_TPS = 5.0

#IAT logic
IAT_RISE_SECONDS = 5.0
IAT_FALL_SECONDS = 15.0

ADVANCE_RPM_MIN = 2000.0
ADVANCE_RPM_MAX = 4500.0
ADVANCE_MAP_MIN = 40.0
ADVANCE_MAP_MAX = 180.0
ADVANCE_RPM_BLEND = 300.0
ADVANCE_MAP_BLEND = 10.0

# Name, RPM change, MAP change Profiles, where scenarios are applied.
OPERATING_PROFILES = [
    ("original", 0.0, 0.0),
    ("lower_rpm", -300.0, 0.0),
    ("higher_map", 0.0, 8.0),
    ("lower_rpm_higher_map", -300.0, 8.0),
]


# For synthetic data cases.
# Name, AFR increase, IAT increase (Celsius), timing (degrees).
SCENARIOS = [
    ("time_only", 0.0, 0.0, 0.0),
    ("afr_plus_0.5", 0.5, 0.0, 0.0),
    ("afr_plus_1.0", 1.0, 0.0, 0.0),
    ("afr_plus_2.0", 2.0, 0.0, 0.0),
    ("afr_plus_3.0", 3.0, 0.0, 0.0),
    ("afr_plus_4.0", 4.0, 0.0, 0.0),
    ("iat_plus_5", 0.0, 5.0, 0.0),
    ("iat_plus_10", 0.0, 10.0, 0.0),
    ("iat_plus_35", 0.0, 35.0, 0.0),
    ("advance_plus_2", 0.0, 0.0, 2.0),
    ("advance_plus_4", 0.0, 0.0, 4.0),
    ("combined", 1.0, 5.0, 2.0),
    ("combined_strong", 3.0, 35.0, 2.0),
    ("combined_severe", 4.0, 40.0, 4.0),
]
#For printing only
REVIEW_SCENARIOS = [
    "afr_plus_2.0",
    "iat_plus_10",
    "advance_plus_4",
    "combined"
]

# Choose "development" or "test".
GENERATION_SPLIT = "test"

OUTPUT_FOLDERS = {
    "development": "map_scenarios_v3",
    "test": "map_scenarios_test",
}


def main():
    tune_maps = read_tune_maps(DATA_DIR / "calibration_maps" / "CurrentTune.msq")
    pull_windows = pd.read_csv(DATA_DIR / "pull_windows.csv")
    development = pull_windows[
    pull_windows["split"] == GENERATION_SPLIT
]
    print(development[["event_id", "start_s", "end_s"]])

    output_dir = (
    DATA_DIR / "synthetic" / OUTPUT_FOLDERS[GENERATION_SPLIT]
    )
    output_dir.mkdir(parents=True, exist_ok=False)
    saved_files = []

    for _, window in development.iterrows():
        df = pd.read_csv(DATA_DIR / "processed" / window["log"])
        #Crop the wanted pull from the source log.
        b = (
            (df["segment_id"] == window["segment_id"])
            & (df["Time"] >= window["start_s"])
            & (df["Time"] <= window["end_s"])
        )
        base_pull = df[b].copy()
        if base_pull.empty:
            #Stop if the pull contains no data.
            raise ValueError(f"No measurements for {window['event_id']}")

        print(f"Base: {window['event_id']}, rows: {len(base_pull)}")


        # Generate each operating profile from the same time scaled pull.
        for time_scale in TIME_SCALES:
            stretched = stretch_pull(base_pull, time_scale)

            for profile_name, rpm_change, map_change in OPERATING_PROFILES:
                # Change RPM/MAP, then adjust the baseline advance.
                profile_base = change_operating_profile(
                    stretched, rpm_change, map_change, tune_maps
                )
                profile_base = adjust_advance_to_maps(
                    stretched, profile_base, tune_maps
                )

                weight = get_change_weight(profile_base, RAMP_SECONDS)
                # Start each scenario from the profile baseline and apply AFR and IAT changes.
                for scenario, afr, iat, advance in SCENARIOS:
                    variant = change_afr(profile_base, weight, afr)
                    variant = change_iat(
                        variant, iat, IAT_RISE_SECONDS, IAT_FALL_SECONDS
                    )

                    # Adjust advance s for added IAT before injecting the timing fault.
                    variant = adjust_advance_to_maps(
                        profile_base, variant, tune_maps
                    )
                    variant = change_advance(variant, advance)



                    # Check if the scenario requests any sensor changes.
                    # Mark rows where sensor change is applied.
                    # Skip not changed sensor scenarios. Keep time variations.
                    # AI generated implementation
                    has_change = any(value != 0 for value in [afr, iat, advance])
                    sensor_columns = ["AFR", "IAT", "Advance"]
                    difference = variant[sensor_columns] - profile_base[sensor_columns]
                    injected = (difference.abs() > 1e-9).any(axis=1)
                    if has_change and not injected.any():
                        continue
                    #Variant id.
                    variant_id = (
                        f"{window['event_id']}_stretch_{time_scale:.2f}_"
                        f"{profile_name}_{scenario}"
                        
                    ) #Identification data, not given to the model.

                    variant["source_log"] = window["log"]
                    variant["source_event"] = window["event_id"]
                    variant["split"] = window["split"]
                    variant["variant_id"] = variant_id
                    variant["operating_profile"] = profile_name
                    variant["scenario"] = scenario
                    variant["afr_increase"] = afr
                    variant["iat_increase"] = iat
                    variant["iat_rise_seconds"] = IAT_RISE_SECONDS
                    variant["iat_fall_seconds"] = IAT_FALL_SECONDS
                    variant["advance_increase"] = advance
                    variant["advance_rpm_min"] = ADVANCE_RPM_MIN
                    variant["advance_rpm_max"] = ADVANCE_RPM_MAX
                    variant["advance_map_min"] = ADVANCE_MAP_MIN
                    variant["advance_map_max"] = ADVANCE_MAP_MAX
                    variant["advance_rpm_blend"] = ADVANCE_RPM_BLEND
                    variant["advance_map_blend"] = ADVANCE_MAP_BLEND
                    variant["rpm_change_requested"] = rpm_change
                    variant["map_change_requested"] = map_change
                    variant["ramp_seconds"] = RAMP_SECONDS
                    variant["load_map_min"] = MIN_MAP
                    variant["load_tps_min"] = MIN_TPS
                    variant["source_start_s"] = window["start_s"]
                    variant["source_end_s"] = window["end_s"]

                    # Remove the recorded RPM rate and calculate it again from the modified data.
                    variant = variant.drop(columns=["rpm/s"], errors="ignore")
                    
                    groups = variant.groupby("segment_id")
                    dt = groups["Time"].diff()
                    variant["rpm_rate"] = groups["RPM"].diff() / dt.where(dt > 1e-6)
                    validate_variant(base_pull, variant, time_scale, afr, iat, advance, window, profile_base, tune_maps) 

                    output_path = output_dir / f"{variant_id}.csv"
                    variant.to_csv(output_path, index=False)
                    print(f"Saved: {output_path.name}")

                    saved_files.append({
                        "file": output_path.name,
                        "source_log": window["log"],
                        "source_event": window["event_id"],
                        "operating_profile": profile_name,
                        "rpm_change_requested": rpm_change,
                        "map_change_requested": map_change,
                        "split": window["split"],
                        "scenario": scenario,
                        "time_scale": time_scale,
                        "rows": len(variant),
                        "changed_rows": int(injected.sum()),
                    })
                    if time_scale == 1.10 and scenario in REVIEW_SCENARIOS:
                        elapsed = base_pull["Time"] - base_pull["Time"].iloc[0]
                        sensors = ["RPM", "MAP", "TPS", "AFR", "IAT", "Advance"]
                        fig, axes = plt.subplots(len(sensors), 1, figsize=(12, 12), sharex=True)

                        for ax, sensor in zip(axes, sensors):
                            ax.plot(variant["Time"], base_pull[sensor], label="Original values sharing same time axis")
                            ax.plot(variant["Time"], variant[sensor], label=variant_id)
                            ax.set_ylabel(sensor)
                            ax.legend()
                            ax.grid(True)

                        axes[-1].set_xlabel("Elapsed time (s)")
                        plt.tight_layout()
                        plt.show()
                        plt.close(fig)

    if not saved_files:
        print("No variants generated.")
        return

    # File list for current execution.
    pd.DataFrame(saved_files).to_csv(output_dir / "Run_output.csv", index=False)
    print(f"Generated {len(saved_files)} variants.")

if __name__ == "__main__":
    main()
#Tests for lookup functions
#tune_maps = read_tune_maps(r"C:\Users\matia\Desktop\UWASA\Applied Machine Learning\Speeduino_ML_AI\data\calibration_maps\CurrentTune.msq")
#print("2300 rpm / 140 kPa:", search_advance(tune_maps, 2300, 140))
#print("2300 rpm / 160 kPa:", search_advance(tune_maps, 2300, 160))
#print("2300 rpm / 150 kPa:", search_advance(tune_maps, 2300, 150))
#print("IAT 82 C:", lookup_iat_retard(tune_maps, 82))
#print("IAT 87.5 C:", lookup_iat_retard(tune_maps, 87.5))
#print("IAT 93 C:", lookup_iat_retard(tune_maps, 93))

#original = pd.DataFrame({"RPM": [2300.0],
                         #"MAP": [140.0],
                        #"IAT" : [82.0],
                         #"Advance": [16.0],
                        #})
#changed = original.copy()
#changed["MAP"] = 160.0

#result = adjust_advance_to_maps(original, changed, tune_maps)
#print(original["Advance"].iloc[0])
#print(result["Advance"].iloc[0])
