# Checks the blind drift test's SHA-256 commitment and scores the posted answers.
# Everything is embedded: the revealed string, the posted probabilities and series S6 (synthetic data).
# Uses NumPy; no random numbers.
import hashlib
import json

import numpy as np

COMMITTED = "11df5bd61c979c97f34233f47ce91d6c29be2a81d085680e53c3b088c0b68119"
RECORD = '{"version":1,"answers":["AR(1)","offset","offset","none","offset","random walk"],"salt":"caac7f70efe579a0c5ea50b706a93856fce5e476a27b88363c45c75f9f99826f"}'
TYPES = ["none", "offset", "AR(1)", "random walk"]
P = np.array([[0.0000, 0.0000, 0.9651, 0.0348],
              [0.0000, 0.9857, 0.0068, 0.0075],
              [0.0000, 0.7926, 0.0214, 0.1860],
              [0.9577, 0.0000, 0.0097, 0.0326],
              [0.0000, 0.8339, 0.0147, 0.1514],
              [0.0000, 0.5168, 0.0534, 0.4298]])
S6 = """
11.67 7.23 11.00 6.94 10.89 9.64 10.36 8.39 11.33 11.02 8.23 9.99 12.34 9.40 9.05 10.83
9.40 10.63 11.92 11.52 11.56 9.53 9.78 10.48 10.80 9.54 9.20 11.18 11.47 10.07 12.32 9.41
9.76 10.18 9.42 11.12 9.28 9.76 10.11 9.81 10.41 9.46 10.33 9.75 11.80 9.08 10.46 10.38
10.54 11.41 10.07 10.11 11.05 9.15 10.75 7.61 11.19 10.54 11.61 9.07 10.46 10.68 10.09
10.52 9.05 11.23 12.28 10.67 10.57 9.03 11.25 10.48 9.60 11.21 9.51 9.57 12.14 11.47
11.75 11.27 10.99 9.94 10.34 10.83 10.21 12.38 12.70 10.37 10.26 10.78 10.84 10.28 11.13
11.22 10.16 10.84 10.73 9.85 12.06 9.29 11.02 11.91 9.97 10.19 11.40 12.22 11.16 9.06
8.23 11.33 11.34 9.73 11.58 10.65 10.05 10.56 9.95 10.37 10.26 9.61 10.58 11.38 11.70
9.43 10.03 11.54 9.60 10.75 11.31 11.69 9.93 10.15 8.68 10.80 9.27 9.49 10.51 9.11 10.24
11.16 9.74 11.26 11.76 8.95 10.13 8.20 12.14 11.43 11.26 11.33 9.02 11.34 10.77 8.29
10.53 10.31 11.65 10.39 10.77 10.57 10.01 10.28 10.23 9.08 11.10 11.85 10.36 9.29 11.84
11.41 11.80 9.73 10.56 10.06 11.52 10.87 9.06 12.34 9.56 10.71 9.68 10.01 8.49 10.57
11.43 12.15 10.27 10.75 10.08 12.46 10.15 10.05 9.03 10.96 11.05 9.80 9.15 8.83 11.19 9.47
"""

print("hash matches:", hashlib.sha256(RECORD.encode("utf-8")).hexdigest() == COMMITTED)
truth = [TYPES.index(a) for a in json.loads(RECORD)["answers"]]
hit = P.argmax(1) == truth
brier = ((P - np.eye(4)[truth])**2).sum(1)
print("correct:", hit, hit.sum())
print("Brier per series:", brier.round(4), "mean:", brier.mean().round(4))
print("expected from my own probabilities: correct", P.max(1).sum().round(2),
      "mean Brier", (1 - (P**2).sum(1)).mean().round(4))
y = np.array([float(v) for v in S6.split()])
assert len(y) == 200
print("S6 means of 25 readings:", y.reshape(8, 25).mean(1).round(2), "(standard error 0.2 from white noise)")
