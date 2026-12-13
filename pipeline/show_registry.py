"""Step 5 - show the MLflow Model Registry state of the Iris model.

Needs: kubectl port-forward -n mlflow svc/mlflow 5000:5000
Usage: python pipeline/show_registry.py [--promote VERSION]
"""
import argparse
import os
import warnings

warnings.filterwarnings("ignore")
from mlflow.tracking import MlflowClient  # noqa: E402

URI = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5000")
NAME = "iris-classifier"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--promote", help="move this version Staging -> Production")
    args = ap.parse_args()
    c = MlflowClient(tracking_uri=URI, registry_uri=URI)

    if args.promote:
        c.transition_model_version_stage(NAME, args.promote, "Staging")
        print(f"Version {args.promote}: -> Staging")
        c.transition_model_version_stage(NAME, args.promote, "Production",
                                         archive_existing_versions=True)
        print(f"Version {args.promote}: Staging -> Production")

    m = c.get_registered_model(NAME)
    print(f"Registered model : {m.name}")
    print(f"{'Version':<8}{'Stage':<12}{'Run ID':<34}{'test_accuracy':<14}Source")
    for v in sorted(c.search_model_versions(f"name='{NAME}'"), key=lambda v: int(v.version)):
        acc = c.get_run(v.run_id).data.metrics.get("test_accuracy")
        acc = f"{acc:.4f}" if acc is not None else "-"
        print(f"{v.version:<8}{v.current_stage:<12}{v.run_id:<34}{acc!s:<14}{v.source}")
    prod = c.get_latest_versions(NAME, stages=["Production"])
    if prod:
        print(f"\nServing URI      : models:/{NAME}/Production  (= version {prod[0].version})")


if __name__ == "__main__":
    main()
