#!/usr/bin/env bash
# Operator only. One persistent allocation registry per study.
set -euo pipefail
if [[ $# != 4 || ! $2 =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,40}$ ]]; then
    echo 'usage: bash start_model_trial.sh PRIVATE_ROOT TRIAL_NAME MODEL_VERSION DECODING_SETTINGS' >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
umask 077
mkdir -p "$1"
study=$(realpath "$1")
name="distinction-model-$2"
run="$study/$2"
mod=experiments.distinction_003a
d=experiments/distinction_003a
if [[ -e $run ]] || docker container inspect "$name" >/dev/null 2>&1; then
    echo 'Trial name already used' >&2
    exit 2
fi
# Exercise all required isolation settings using a disposable identity fixture.
python -m "$mod.smoke_guest"
mkdir "$run" "$run/channel"
python -m "$mod.model_session" packet "$run/packet"
python -m "$mod.setup_trial" "$run/packet" "$3" "$4" "$run/setup.json"
python -m "$mod.evaluator.service" fresh "$run/private" "$study/issued.sqlite" "$run/setup.json"
python -m "$mod.evaluator.service" serve "$run/private" "$run/channel/oracle.sock" > "$run/service.log" 2>&1 </dev/null &
service_pid=$!
echo "$service_pid" > "$run/service.pid"
cid=""
cleanup() {
    if [[ -n $cid ]]; then docker rm -f "$cid" >/dev/null; fi
    kill "$service_pid" 2>/dev/null || true
}
trap cleanup EXIT
for ((i=0; i<100; i++)); do
    [[ -S $run/channel/oracle.sock ]] && break
    sleep 0.05
done
[[ -S $run/channel/oracle.sock ]]
cid=$(bash "$d/guest.sh" "$name" "$run/packet" "$run/channel")
bash "$d/preflight.sh" "$cid"
echo "$cid" > "$run/guest.id"
trap - EXIT
echo "Guest ready: $name. Expose only its internal shell and /packet/PROMPT.md to one fresh model."
