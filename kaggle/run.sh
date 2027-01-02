#!/usr/bin/env bash
# Keep the latest checkpoint in a private Kaggle dataset, then start the next run.
set -euo pipefail
: "${KAGGLE_USERNAME:?}" "${KAGGLE_API_TOKEN:?}"
kernel="$KAGGLE_USERNAME/sl-sinhala-ai-train-v2"
dataset="$KAGGLE_USERNAME/sl-sinhala-ai-checkpoint-v2"
work="$(mktemp -d)"

# Fail here on a bad token, so that it is never mistaken for a first run.
mine="$(kaggle kernels list --mine --page-size 100 --csv)"

if grep -qi "^$kernel," <<<"$mine"; then
  status="$(kaggle kernels status "$kernel")"
  echo "$status"
  if grep -qiE 'running|queued' <<<"$status"; then
    echo "A run is still active. Nothing to do."
    exit 0
  fi
  kaggle kernels output "$kernel" -p "$work/output"
  if [[ -f "$work/output/metrics.json" && -n "${STATUS_FILE:-}" ]]; then
    cp "$work/output/metrics.json" "$STATUS_FILE"
  fi
  # The app keeps the model it has until this one passes the release gate.
  if [[ -f "$work/output/checkpoint.pt" && -n "${MODEL_FILE:-}" ]] \
      && python tools/release_gate.py "$work/output/metrics.json"; then
    # A failed export must not stop training.
    python tools/export_model.py "$work/output/checkpoint.pt" "$MODEL_FILE" \
      || { echo "::warning::Model export failed"; rm -f "$MODEL_FILE"; }
  fi
fi

found="$(kaggle datasets list --mine --search sl-sinhala-ai-checkpoint-v2 --csv)"
has_dataset=false
if grep -qi "^$dataset," <<<"$found"; then has_dataset=true; fi

if [[ -f "$work/output/checkpoint.pt" ]]; then
  mkdir "$work/dataset"
  cp "$work/output/checkpoint.pt" "$work/dataset/"
  printf '{"title":"sl-sinhala-ai-checkpoint-v2","id":"%s","licenses":[{"name":"CC-BY-SA-4.0"}]}\n' \
    "$dataset" > "$work/dataset/dataset-metadata.json"
  if $has_dataset; then
    kaggle datasets version -p "$work/dataset" -m "checkpoint"
  else
    kaggle datasets create -p "$work/dataset"
  fi
  has_dataset=true
  # Give Kaggle time to register the upload before asking whether it is ready.
  sleep 60
  for _ in $(seq 30); do
    state="$(kaggle datasets status "$dataset")"
    [[ "$state" == *ready* ]] && break
    sleep 20
  done
  [[ "$state" == *ready* ]] || { echo "Checkpoint dataset is not ready"; exit 1; }
fi

resume=()
if $has_dataset; then resume=(--resume); fi
python kaggle/build.py "$KAGGLE_USERNAME" "$work/kernel" "${resume[@]}"
# Hard stop after 6 hours; the script itself finishes after 5.
result="$(kaggle kernels push -p "$work/kernel" --timeout 21600)"
echo "$result"
if grep -qi 'error' <<<"$result"; then exit 1; fi
