"""Steps 4.4 - 4.6: upload the compiled pipeline, create an experiment, run it.

Needs the KFP API reachable on localhost:8080:
  kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8080:80

Usage:
  python pipeline/run_pipeline.py [--wait]
"""
import argparse
import os
import sys
from pathlib import Path

import kfp

HOST = os.environ.get("KFP_HOST", "http://localhost:8080")
PIPELINE_NAME = "iris-classification-pipeline"
EXPERIMENT = "iris-experiment"
YAML = Path(__file__).with_name("iris_pipeline.yaml")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", action="store_true", help="wait for the run to finish")
    ap.add_argument("--version", default=None, help="pipeline version name")
    ap.add_argument("--register", action="store_true", help="register + promote model in MLflow")
    ap.add_argument("--host", default=HOST, help="KFP API / UI address (env KFP_HOST)")
    args = ap.parse_args()

    client = kfp.Client(host=args.host)

    # 4.4 upload (new pipeline, or a new version of the existing one)
    pid = client.get_pipeline_id(PIPELINE_NAME)
    if pid is None:
        p = client.upload_pipeline(str(YAML), pipeline_name=PIPELINE_NAME,
                                   description="Iris: preprocess -> train -> evaluate")
        pid = p.pipeline_id
        print(f"Uploaded pipeline '{PIPELINE_NAME}' id={pid}")
    else:
        from datetime import datetime
        vname = args.version or datetime.now().strftime("v%Y%m%d-%H%M%S")
        client.upload_pipeline_version(str(YAML), pipeline_version_name=vname, pipeline_id=pid)
        print(f"Uploaded new version '{vname}' of pipeline id={pid}")
    versions = client.list_pipeline_versions(pid, sort_by="created_at desc", page_size=1)
    vid = versions.pipeline_versions[0].pipeline_version_id

    # 4.5 experiment + run
    exp = client.create_experiment(EXPERIMENT, description="Iris classification runs")
    print(f"Experiment '{EXPERIMENT}' id={exp.experiment_id}")
    run = client.run_pipeline(
        experiment_id=exp.experiment_id,
        job_name=f"iris-run-{vid[:8]}",
        pipeline_id=pid,
        version_id=vid,
        params={"test_size": 0.2, "n_estimators": 100, "max_depth": 5, "register": args.register},
    )
    print(f"Run started: id={run.run_id}")
    print(f"UI: {args.host}/#/runs/details/{run.run_id}")

    # 4.6 monitor
    if args.wait:
        state = wait_for_run(client, run.run_id)
        print(f"Run finished with state: {state}")
        if state != "SUCCEEDED":
            sys.exit(1)  # fails the CI build (Jenkins)


def wait_for_run(client, run_id, timeout=4800, every=15):
    """Poll the run state; tolerate short API outages (e.g. a port-forward restart)."""
    import time
    start, last = time.time(), None
    while time.time() - start < timeout:
        try:
            state = str(client.get_run(run_id).state)
        except Exception as e:  # noqa: BLE001
            print(f"  ... API not reachable ({type(e).__name__}), retrying")
            time.sleep(every)
            continue
        if state != last:
            print(f"  [{int(time.time() - start):>4}s] state: {state}")
            last = state
        if state in ("SUCCEEDED", "FAILED", "SKIPPED", "CANCELED"):
            return state
        time.sleep(every)
    return "TIMEOUT"


if __name__ == "__main__":
    main()
