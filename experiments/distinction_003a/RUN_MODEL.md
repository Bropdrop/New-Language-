# Operator runbook for one future model trial

Keep this runbook, the repository, service directory, allocation registry, model settings, pilot reports and the host shell on the operator side. Deliver only the four files in the exported packet and access to the running guest. The investigator starts with [this exact prompt](packet/PROMPT.md).

## Provision the trial

Use an administrator-controlled Linux Docker host with delegated cgroup v2 CPU, memory and PID controllers. The host needs Python 3.10+, Docker and the pinned Python image used in guest.sh. The offline reproduction requires only Python and shell utilities. Download the image on the operator side before the guest starts.

Prepare a **new model context** with no previous conversation, repository checkout, workspace memory, internet, app connectors, host files, credentials or secondary investigators. The only tool should execute commands as the unprivileged user **inside this specific container**. A trusted adapter may use `docker exec` on the host. Giving the investigator the host Docker client, socket or arbitrary host shell defeats the isolation. Disable external tool routing and record actual model version, decoding settings and usage availability. Never send the implementation session, this runbook or the operator's logs to the investigator.

From the repository root set `MODEL_VERSION` and `DECODING_SETTINGS` to the actual frozen values. Select a private persistent study directory and a new short trial name. Keep the same private allocation registry for subsequent trials. For example, run

```bash
: "${MODEL_VERSION:?set the actual model identifier}"
: "${DECODING_SETTINGS:?record settings or which settings the provider withholds}"
export STUDY=/srv/private/distinction003
export TRIAL=trial01
bash experiments/distinction_003a/start_model_trial.sh \
  "$STUDY" "$TRIAL" "$MODEL_VERSION" "$DECODING_SETTINGS"
```

The script tests the guest boundary on a disposable identity fixture, freezes the actual packet, operator sources, model and setup, then allocates a fresh table by operating-system randomness. It excludes exposed pilot tables, known embedded regression rules and every allocation in the registry, including abandoned draws. It archives a salted world commitment tied to the setup hash. The investigator cannot read the registry, setup or salt. A new issued table can still share population behaviour with another rule.

The guest mounts just four read-only public files and a single Unix socket. The oracle has its own process and persistent request journal. The guest has loopback only, a read-only root, an unprivileged user, one CPU, 256 MiB, 64 PIDs, a 32 MiB scratch area and a 900-second lifetime. The script checks actual kernel cgroup values before it authorizes connecting the investigator. Short Unix-socket paths are required by Linux. A failed preflight means the live trial stays unrun on that host.

## Investigator handoff

Start the model's single fresh session using the contents of `/packet/PROMPT.md` verbatim. Set its shell working directory to `/work`. The investigator reads `/packet/CONTRACT.md`, queries populations and freezes its one terminal decision using

```sh
python /packet/client.py observe STATE
python /packet/client.py submit /work/proposal.json
```

A stop is also a terminal decision. The broker admits at most 32 distinct length-12 observations and 40 total requests. It returns a canonical submission digest and closes permanently. There is no answer-dependent retry or evaluator feedback to the model.

## Close and independently evaluate

Disconnect the model after its terminal decision or at expiry. Preserve the model conversation and tool/billing records on the operator side. Run these commands on the host. `close` preserves existing submissions and records an operator-attributed exhaustion if the guest expired without submitting.

```bash
run="$STUDY/$TRIAL"
mod=experiments.distinction_003a
docker rm -f "$(cat "$run/guest.id")"
python -m "$mod.evaluator.service" close "$run/private"
python -m "$mod.evaluator.service" export "$run/private" "$run/frozen.json"
sha256sum "$run/setup.json" "$run/private/commitment.json" "$run/frozen.json" > "$run/pre-evaluation.sha256"
kill "$(cat "$run/service.pid")"
```

Before scoring, store the hash file in the operator's append-only trial log. Prepare `$run/usage.json` from the provider's actual accounting. Include `model_version` (the frozen identifier), `experimental_model_calls`, `paid_inference_calls`, `input_tokens` and `output_tokens`. Integer values are counts. Use JSON null for each unavailable count. Keep endpoint interactions separate from model/provider calls. Then run

```bash
python -m "$mod.model_session" evaluate "$run/private" "$run/frozen.json" \
  "$run/usage.json" "$run/evaluation.json"
```

The evaluator rechecks the salted world and setup commitments, exported journal and submission digest. Separate numerical implementations must agree on the observations, certificate, all predictions and scope. Archive the result and any failure. Keep reserved evaluation outside the investigator session.

## Isolation observed during implementation

The deterministic pilot staged a reviewed investigator and its two public Python modules in a separate process with a minimal environment and socket. It had ordinary host filesystem permissions. That arrangement enforces the message schema and permits code inspection but cannot blind an adversarial process or a model with other tools.

The disposable Docker probe exercised the actual packet, absence of the checkout and Docker socket in the guest, loopback-only network, unprivileged UID, population-only reply, rejection of a rule request and closure after freeze. On the available rootless daemon the cgroup driver was `none`. The guest saw a four-CPU quota, a 16 GiB memory ceiling and no PID ceiling. The live-trial preflight rejected that host. A separate compatible host and appropriately restricted model/tool session are required. No experimental model interaction was run. [Measured probe](runtime/guest_probe.json)
