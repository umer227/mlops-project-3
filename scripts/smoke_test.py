"""Smoke test for the deployed model: predictions through the NGINX Ingress.

Usage: python scripts/smoke_test.py [BASE_URL] [N_REQUESTS]   (default http://localhost:8081, 30)
Exit code 1 if the endpoint is down or a prediction is wrong (fails the Jenkins build).
"""
import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8081"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 30
COLUMNS = ["sepal_length", "sepal_width", "petal_length", "petal_width"]
CASES = [([5.1, 3.5, 1.4, 0.2], 0), ([6.0, 2.7, 5.1, 1.6], 1), ([6.9, 3.1, 5.4, 2.1], 2)]
NAMES = ["setosa", "versicolor", "virginica"]


def predict(rows):
    body = json.dumps({"dataframe_split": {"columns": COLUMNS, "data": rows}}).encode()
    req = urllib.request.Request(f"{BASE}/invocations", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["predictions"]


def main():
    with urllib.request.urlopen(f"{BASE}/ping", timeout=30) as r:
        print(f"GET {BASE}/ping -> {r.status}")
    preds = predict([c[0] for c in CASES])
    ok = True
    for (x, want), got in zip(CASES, preds):
        mark = "OK" if int(got) == want else "WRONG"
        ok &= mark == "OK"
        print(f"  {x} -> {int(got)} ({NAMES[int(got)]})  expected {want}  {mark}")
    for i in range(N):
        predict([CASES[i % 3][0]])
    print(f"{N} more prediction requests through NGINX: all answered")
    if not ok:
        sys.exit("smoke test FAILED: wrong prediction")
    print("smoke test PASSED")


if __name__ == "__main__":
    main()
