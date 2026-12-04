import pandas as pd

from sklearn.base import clone # Create a new, unfitted model for each comparison.
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
# Combine feature scaling and logistic regression into one pipeline.
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score,precision_score,recall_score,f1_score,cohen_kappa_score,confusion_matrix,)

from features import (DATA_DIR,read_tune_maps,load_original_data,load_synthetic_data,add_temporal_features,split_data,)
# Features that the model will use. 
# Compare five current sensor values with the same values + four temporal features.
RAW_FEATURES = ["RPM", "MAP", "AFR", "IAT", "Advance"]

TEMPORAL_FEATURES = [
    "afr_rate",
    "map_rate",
    "afr_mean_5",
    "afr_std_5",
]

FEATURE_SETS = {
    "raw": RAW_FEATURES,
    "with_temporal": RAW_FEATURES + TEMPORAL_FEATURES,
}



def create_models():
    return {
        "logistic_regression": make_pipeline(
            StandardScaler(), #Important for scaling the values of different features to same scale, so that they do not cause problems with the model.
            LogisticRegression(max_iter=1000, class_weight="balanced") # Allow 1000 optimization cycles, Balanced weight gives more weight to the less general class.
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=100, # Train 100 decision trees. More trees may reduce the overfitting of an individual tree.
            max_depth=6, # Limits the depth of the trees, meaning limit the complexity of rules and small differences.
            min_samples_leaf=5, # Each leaf has at least 5 samples.
            class_weight="balanced", # More weight to theless general class
            random_state=42, #Makes results reproducable.
            n_jobs=-1 #Use all the cpu cores available for learning.
        ),
    }


def evaluate_model(model, data, features):
    y_true = data["risk_label"] # Target classes
    y_pred = model.predict(data[features]) # Classes predicted by models. Data[features] ensures that model receives only the features it should use. 

    scores = {
        "accuracy": accuracy_score(y_true, y_pred),  # How many of all rows were classified correctly.
        "precision": precision_score(y_true, y_pred, zero_division=0), # How many predicted risk rows were actually labeled as risk.
        "recall": recall_score(y_true, y_pred, zero_division=0), # How many rows labeled as risk were detected by the model.
        "f1": f1_score(y_true, y_pred, zero_division=0), # Combines precision and recall, a low value in either lowers this score.
        "kappa": cohen_kappa_score(y_true, y_pred), # How much better predictions match labels than expected by chance.
    }

    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1]) # Count correct and incorrect predictions for classes 0 and 1.

    return scores, matrix # Return the scores and confusion matrix.

# Read tuning maps and load original and synthetic data with risk labels.
# Mark synthetic rows so their test results can be shown separately.
def prepare_data():
    tune_maps = read_tune_maps(
        DATA_DIR / "calibration_maps" / "CurrentTune.msq"
    )

    original = load_original_data(tune_maps)
    synthetic = load_synthetic_data(tune_maps)
    synthetic["data_origin"] = "synthetic"

    # Combine original and synthetic rows and calculate temporal features.
    # Build a group ID for each source event.
    df = pd.concat([original, synthetic], ignore_index=True)
    df = add_temporal_features(df)
    df["group_id"] = df["source_log"] + "::" + df["source_event"]

    # Remove rows with missing labels or features from both comparisons.
    # Convert labels to integers and return the training, validation and test data.
    required = RAW_FEATURES + TEMPORAL_FEATURES + ["risk_label"]
    model_data = df.dropna(subset=required).copy()
    model_data["risk_label"] = model_data["risk_label"].astype(int)

    return split_data(model_data)

# Save the trained model, scores, confusion matrixes and settings.
def save_outputs(final_model, test, validation_results):
    import json
    import platform
    import joblib
    import sklearn
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay
    # Create the results folder and save training and validation scores as CSV.
    output_dir = DATA_DIR.parent / "reports" / "model_results"
    output_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(validation_results).to_csv(
        output_dir / "validation_comparison.csv", index=False
    )
    # Save the trained forest and the feature names in their input order. # Model can be loaded later with no extra training, if we want to test with another dataset for example.
    joblib.dump(
        {"model": final_model, "features": RAW_FEATURES},
        output_dir / "random_forest_final.joblib"
    )

    # Select original, synthetic or all test rows.
    # Skip empty datasets.
    test_results = []

    for name in ["original", "synthetic", "combined"]:
        subset = test if name == "combined" else test[test["data_origin"] == name]

        if subset.empty:
            continue
        # Calculate test scores and collect them with the dataset name and row count.
        scores, matrix = evaluate_model(final_model, subset, RAW_FEATURES)
        test_results.append({"dataset": name, "rows": len(subset), **scores})
        # Save the confusion matrix with target classes as rows and predictions as columns. Each dataset will have its own name.
        pd.DataFrame(
            matrix,
            index=["true_0", "true_1"],
            columns=["predicted_0", "predicted_1"]
        ).to_csv(output_dir / f"confusion_{name}.csv")
        # Draw and save the confusion matrix, then close the figure.
        display = ConfusionMatrixDisplay(matrix, display_labels=[0, 1])
        display.plot(cmap="Blues", values_format="d", colorbar=False)
        display.ax_.set_title(f"Final test: {name}")
        display.figure_.tight_layout()
        display.figure_.savefig(
            output_dir / f"confusion_{name}.png", dpi=300
        )
        plt.close(display.figure_)
    # Save the scores for original, synthetic and combined test data.
    pd.DataFrame(test_results).to_csv(
        output_dir / "final_test_metrics.csv", index=False
    )
    #AI generated metadata and other info
    # Collect software versions, feature names and model settings.
    metadata = {
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "features": RAW_FEATURES,
        "model_parameters": final_model.get_params(),
    }

    with open(output_dir / "model_metadata.json", "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2)

    print(f"Results saved to: {output_dir}")


def main():
    # Prepare the datasets, create model templates and start an empty results list.
    print("Preparing data...")
    train, validation, test = prepare_data()

    models = create_models()
    results = []

    # Train a fresh model for each model and feature combination.
    # Use training features as inputs and risk labels as targets
    for feature_name, features in FEATURE_SETS.items():
        for model_name, template in models.items():
            print(f"\nTraining: {model_name}, features: {feature_name}")
            
            model = clone(template)
            model.fit(train[features], train["risk_label"])
            # Evaluate the trained model on its training data and print the scores.
            train_scores, _ = evaluate_model(model, train, features)
            print("Training scores:")
            print(pd.Series(train_scores).round(4))
            print("Validation scores:")

            # Evaluate on validation data without refitting.
            # Save validation scores, and training scores save with a "train_" prefix.
            scores, matrix = evaluate_model(model, validation, features)
            results.append({
                "model": model_name,
                "features": feature_name,
                **scores,
                **{
                    f"train_{metric}": value
                    for metric, value in train_scores.items()
                },
            })
            # Print validation scores and the confusion matrix for comparison.
            print(pd.Series(scores).round(4))
            print("Confusion matrix: rows=true, columns=predicted")
            print(matrix)
    # Print training and validation scores for all four comparisons.
    print("\nValidation comparison:")
    print(pd.DataFrame(results).round(4).to_string(index=False))
    # Train the selected model using only the five raw features.
    final_model = create_models()["random_forest"]
    final_model.fit(train[RAW_FEATURES], train["risk_label"])

    # Evaluate the final model separately on original and synthetic data.
    for origin in ["original", "synthetic"]:
        subset = test[test["data_origin"] == origin]

        if subset.empty:
            continue

        scores, matrix = evaluate_model(final_model, subset, RAW_FEATURES)

        # Print the dataset name, row count, test scores and confusion matrix.
        print(f"\nFinal test: {origin}, rows: {len(subset)}")
        print(pd.Series(scores).round(4))
        print("Confusion matrix: rows=true, columns=predicted")
        print(matrix)

    #Finally evaluate model and print the results of the combined test dataset with synthetic and original data mixed, as the most realistic approach.
    scores, matrix = evaluate_model(final_model, test, RAW_FEATURES)

    print(f"\nFinal test: combined, rows: {len(test)}")
    print(pd.Series(scores).round(4))
    print("Confusion matrix: rows=true, columns=predicted")
    print(matrix)
    save_outputs(final_model, test, results)
    #DONE


if __name__ == "__main__":
    main()
