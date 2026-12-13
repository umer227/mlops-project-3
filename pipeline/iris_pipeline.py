"""Step 4 - Iris classification pipeline for Kubeflow Pipelines.

Components (step 4.2):
  A. load_and_preprocess : load Iris, clean, stratified train/test split
  B. train_model         : StandardScaler + RandomForest, saves model.joblib
  C. evaluate_model      : accuracy / F1 / confusion matrix on the test set

Compile (step 4.3):
  python pipeline/iris_pipeline.py      ->  pipeline/iris_pipeline.yaml
"""
from pathlib import Path

from kfp import compiler, dsl
from kfp.dsl import ClassificationMetrics, Dataset, Input, Metrics, Model, Output

BASE_IMAGE = "python:3.10-slim"
# same versions as the MLflow serving image (ghcr.io/mlflow/mlflow:v2.22.2)
PACKAGES = ["pandas==2.3.2", "scikit-learn==1.7.1", "joblib==1.5.2"]
MLFLOW_PACKAGES = ["mlflow-skinny==2.22.2", "cloudpickle==3.1.1"]
MLFLOW_URI = "http://mlflow.mlflow.svc.cluster.local:5000"


# --------------------------------------------------------------------------- A
@dsl.component(base_image=BASE_IMAGE, packages_to_install=PACKAGES)
def load_and_preprocess(
    test_size: float,
    random_state: int,
    train_data: Output[Dataset],
    test_data: Output[Dataset],
):
    """Load the Iris dataset, clean it and split it into train / test CSV files."""
    import pandas as pd
    from sklearn.datasets import load_iris
    from sklearn.model_selection import train_test_split

    iris = load_iris(as_frame=True)
    df = iris.frame.rename(columns=lambda c: c.replace(" (cm)", "").replace(" ", "_"))
    before = len(df)
    df = df.dropna().drop_duplicates()
    print(f"Loaded {before} rows, {len(df)} after removing missing/duplicate rows")

    train, test = train_test_split(
        df, test_size=test_size, random_state=random_state, stratify=df["target"]
    )
    train.to_csv(train_data.path, index=False)
    test.to_csv(test_data.path, index=False)
    train_data.metadata.update({"rows": len(train), "features": df.shape[1] - 1})
    test_data.metadata.update({"rows": len(test)})
    print(f"Train rows: {len(train)}  Test rows: {len(test)}")


# --------------------------------------------------------------------------- B
@dsl.component(base_image=BASE_IMAGE, packages_to_install=PACKAGES)
def train_model(
    train_data: Input[Dataset],
    n_estimators: int,
    max_depth: int,
    random_state: int,
    model: Output[Model],
    train_metrics: Output[Metrics],
):
    """Train a StandardScaler + RandomForest pipeline and save it with joblib."""
    import joblib
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    df = pd.read_csv(train_data.path)
    X, y = df.drop(columns=["target"]), df["target"]

    clf = Pipeline([
        ("scaler", StandardScaler()),
        ("rf", RandomForestClassifier(
            n_estimators=n_estimators, max_depth=max_depth, random_state=random_state)),
    ])
    clf.fit(X, y)

    acc = float(clf.score(X, y))
    train_metrics.log_metric("train_accuracy", round(acc, 4))
    joblib.dump(clf, model.path)
    model.metadata.update({
        "framework": "scikit-learn",
        "algorithm": "RandomForestClassifier",
        "n_estimators": n_estimators,
        "max_depth": max_depth,
    })
    print(f"Training accuracy: {acc:.4f}  -> model saved to {model.path}")


# --------------------------------------------------------------------------- C
@dsl.component(base_image=BASE_IMAGE, packages_to_install=PACKAGES)
def evaluate_model(
    test_data: Input[Dataset],
    model: Input[Model],
    metrics: Output[Metrics],
    confusion: Output[ClassificationMetrics],
) -> float:
    """Evaluate the trained model on the held-out test set."""
    import joblib
    import pandas as pd
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

    labels = ["setosa", "versicolor", "virginica"]
    df = pd.read_csv(test_data.path)
    X, y = df.drop(columns=["target"]), df["target"]

    clf = joblib.load(model.path)
    pred = clf.predict(X)

    acc = float(accuracy_score(y, pred))
    f1 = float(f1_score(y, pred, average="macro"))
    metrics.log_metric("test_accuracy", round(acc, 4))
    metrics.log_metric("f1_macro", round(f1, 4))
    confusion.log_confusion_matrix(labels, confusion_matrix(y, pred).tolist())
    print(f"Test accuracy: {acc:.4f}  F1 (macro): {f1:.4f}")
    return acc


# --------------------------------------------------------------------------- D
@dsl.component(base_image=BASE_IMAGE, packages_to_install=PACKAGES + MLFLOW_PACKAGES)
def register_model(
    model: Input[Model],
    test_data: Input[Dataset],
    test_accuracy: float,
    n_estimators: int,
    max_depth: int,
    tracking_uri: str,
    model_name: str,
) -> str:
    """Step 5 - log the run to MLflow, register the model and promote it
    None -> Staging -> Production (older Production versions are archived)."""
    import time

    import joblib
    import mlflow
    import mlflow.sklearn
    import pandas as pd
    from mlflow.models import infer_signature
    from mlflow.tracking import MlflowClient

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment("iris-kubeflow")
    clf = joblib.load(model.path)
    X = pd.read_csv(test_data.path).drop(columns=["target"])

    with mlflow.start_run(run_name="kfp-iris") as run:
        mlflow.log_params({"n_estimators": n_estimators, "max_depth": max_depth,
                           "algorithm": "RandomForestClassifier"})
        mlflow.log_metric("test_accuracy", test_accuracy)
        info = mlflow.sklearn.log_model(
            clf, artifact_path="model",
            signature=infer_signature(X, clf.predict(X)),
            input_example=X.head(3),
            registered_model_name=model_name,
        )
    client = MlflowClient()
    version = client.get_latest_versions(model_name, stages=["None"])[0].version
    print(f"Registered '{model_name}' version {version} (run {run.info.run_id})")

    client.transition_model_version_stage(model_name, version, "Staging")
    print(f"Version {version}: None -> Staging")
    time.sleep(2)
    client.transition_model_version_stage(model_name, version, "Production",
                                          archive_existing_versions=True)
    print(f"Version {version}: Staging -> Production")
    return f"models:/{model_name}/{version}"


# --------------------------------------------------------------------- pipeline
@dsl.pipeline(
    name="iris-classification-pipeline",
    description="Load/preprocess -> train -> evaluate an Iris classifier",
)
def iris_pipeline(
    test_size: float = 0.2,
    n_estimators: int = 100,
    max_depth: int = 5,
    random_state: int = 42,
    register: bool = False,
    min_accuracy: float = 0.9,
    mlflow_tracking_uri: str = MLFLOW_URI,
    model_name: str = "iris-classifier",
):
    data = load_and_preprocess(test_size=test_size, random_state=random_state)
    data.set_display_name("A. Load & preprocess data")

    trained = train_model(
        train_data=data.outputs["train_data"],
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
    )
    trained.set_display_name("B. Train model")

    evaluated = evaluate_model(
        test_data=data.outputs["test_data"],
        model=trained.outputs["model"],
    )
    evaluated.set_display_name("C. Evaluate model")

    # D. only good models are packaged/registered (quality gate)
    with dsl.If(register == True):  # noqa: E712
        with dsl.If(evaluated.outputs["Output"] >= min_accuracy):
            reg = register_model(
                model=trained.outputs["model"],
                test_data=data.outputs["test_data"],
                test_accuracy=evaluated.outputs["Output"],
                n_estimators=n_estimators,
                max_depth=max_depth,
                tracking_uri=mlflow_tracking_uri,
                model_name=model_name,
            )
            reg.set_display_name("D. Register model in MLflow")


if __name__ == "__main__":
    out = Path(__file__).with_name("iris_pipeline.yaml")
    compiler.Compiler().compile(iris_pipeline, str(out))
    print(f"Compiled pipeline -> {out}")
