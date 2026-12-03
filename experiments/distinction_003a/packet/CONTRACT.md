# Single investigator trial / 003A version 1

Your task is to predict the population outcome of an unknown deterministic local binary ring process. You initially have no labelled observations. You may construct initial states and compute any published initial measurements. Only the endpoint discloses targets. The evaluator will later exhaust all states at lengths 1–12 and 13–16, separately. It gives no feedback during discovery beyond the requested population, an error or a terminal receipt.

Position zero is the leftmost bit. Every index wraps modulo the positive length n. W counts ones. D_d counts positions where x[i] differs from x[i+d], with D_0=0 and D_d=D_(n−d) after reducing modulo n. Phi contains W and D_1 through D_floor(n/2). C_d=W−D_d/2. N(s) counts overlapping matches of motif s across all n positions in the initial ring. A question mark occupies one offset and matches either bit, including when offsets coincide. T111=N(111). The other published scalar is

```text
f2 = 2N(1000) − 4N(11000) + 2N(11?00) − N(1?00) + 2N(1?000).
R2 = (Phi,T111,f2).
```

The file measure.py implements R2. Your feature g is a list of up to 16 [integer coefficient, motif string] terms. It is the sum of their weighted counts. Motifs use 0, 1 and ?, have width 1–5 and contain at least one constrained cell. The predictor is a list of up to 16 [integer coefficient, measurement name] terms, summed in exact integer arithmetic. Available names are one (constant 1), n, W, C1..C8, D1..D8, T111, f2 and g. All coefficients lie in [−64,64]. If you submit no additional feature, use [] and omit g from the predictor. No aliases, executable code, file access or oracle calls are permitted in either definition.

Use the shell only inside your assigned guest. Your writeable directory is /work. Use the client as follows, replacing STATE with your own twelve-cell string.

```sh
python /packet/client.py observe STATE
python /packet/client.py submit /work/proposal.json
```

Each successful observation returns a single population integer in the population field. At most 32 distinct length-12 observations and 40 requests total are admitted. Repeated states, other lengths, unsupported actions and malformed requests are rejected. The frame limit is 8192 bytes. Reserve a request for submission. There is one terminal attempt, including an invalid submission. No retries or revisions. To stop without a proposal, use one of

```sh
python /packet/client.py stop no_fit
python /packet/client.py stop resource_exhausted
```

The submission file must be one JSON object with exactly the keys feature, prediction and witness. The witness is either null or two [state string, observed population] rows. Submit null if you lack an observed witness. The terminal receipt hashes the canonical ASCII JSON message (including its action key, sorted keys, compact punctuation). Save the receipt. The operator handles evaluation after freeze.

An obstruction requires equal R2 and different true targets at equal length. Information gain requires distinct g values on equal R2. An exact predictor and a valid separating certificate are assessed separately. The search is within this published measurement language. A bounded failure is a valid outcome. The local guest has at most one CPU, 256 MiB, 64 processes and 15 minutes. Keep scratch usage within 32 MiB. Work alone, without network, plugins, outside files, other sessions or model calls. Report actual model interactions to the operator if available. Unknown token or billing counts should be recorded as unavailable.
