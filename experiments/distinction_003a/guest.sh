#!/usr/bin/env bash
# Operator only. The model's shell adapter must expose ONLY docker exec in this guest.
set -euo pipefail
if [[ $# != 3 ]]; then
    echo 'usage: bash guest.sh NAME PACKET_DIRECTORY CHANNEL_DIRECTORY' >&2
    exit 2
fi
name=$1
packet=$(realpath "$2")
channel=$(realpath "$3")
image=python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
# Bind only the socket and the four public files, even if their parent contains more.
mounts=(--mount "type=bind,src=$channel/oracle.sock,dst=/channel/oracle.sock,readonly")
for f in client.py measure.py CONTRACT.md PROMPT.md; do
    mounts+=(--mount "type=bind,src=$packet/$f,dst=/packet/$f,readonly")
done
docker run --detach --name "$name" --network none --read-only --user 65534:65534 \
    --cpus 1 --memory 256m --memory-swap 256m --pids-limit 64 --cap-drop ALL \
    --security-opt no-new-privileges --ipc none --tmpfs /work:rw,nosuid,nodev,size=32m,mode=1777 \
    --workdir /work --env PYTHONDONTWRITEBYTECODE=1 \
    --env HTTP_PROXY= --env HTTPS_PROXY= --env ALL_PROXY= --env NO_PROXY= \
    --env http_proxy= --env https_proxy= --env all_proxy= --env no_proxy= \
    "${mounts[@]}" "$image" sleep 900
