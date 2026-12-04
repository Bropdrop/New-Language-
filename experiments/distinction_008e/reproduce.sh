#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"
if [ "$#" -eq 2 ]; then
  python -m experiments.distinction_008e.replay "$1" "$2"
elif [ "$#" -eq 0 ]; then
  scratch=$(mktemp -d)
  trap 'rm -rf -- "$scratch"' EXIT
  acquire() {
    git init -q "$1"
    git -C "$1" fetch -q --depth=1 https://github.com/Bropdrop/WolfAlibi.git "$2"
    git -C "$1" checkout -q --detach FETCH_HEAD
  }
  acquire "$scratch/sector" 5b0319e141dfc83b32a232399578096165b302af
  acquire "$scratch/action" a951e1dc248111c73f83149759c3960d6ac9521f
  python -m experiments.distinction_008e.replay "$scratch/sector" "$scratch/action"
else
  echo "Usage: bash experiments/distinction_008e/reproduce.sh [SECTOR_CHECKOUT ACTION_CHECKOUT]" >&2
  exit 2
fi
