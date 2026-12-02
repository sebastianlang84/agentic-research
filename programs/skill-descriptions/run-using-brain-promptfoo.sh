#!/usr/bin/env bash
set -euo pipefail

provider=${1:?usage: run-using-brain-promptfoo.sh codex|claude OUTPUT.json}
output_path=$(realpath -m "${2:?usage: run-using-brain-promptfoo.sh codex|claude OUTPUT.json}")
program_dir=$(cd "$(dirname "$0")" && pwd)

case "$provider" in
  codex) config_name=promptfoo.using-brain.codex.yaml ;;
  claude) config_name=promptfoo.using-brain.claude.yaml ;;
  *) echo "provider must be codex or claude" >&2; exit 2 ;;
esac

eval_root=$(mktemp -d /tmp/using-brain-promptfoo.XXXXXX)
trap 'rm -rf -- "$eval_root"' EXIT
mkdir -p "$eval_root/config" "$(dirname "$output_path")"

npm_config_cache="$eval_root/npm-cache" npm install \
  --prefix "$eval_root" \
  --ignore-scripts \
  --no-audit \
  --no-fund \
  promptfoo@0.122.0 \
  @anthropic-ai/claude-agent-sdk@0.3.220

cp "$program_dir/$config_name" "$eval_root/config/"
cp "$program_dir/generate-using-brain-tests.cjs" "$eval_root/config/"
cp "$program_dir/cases.json" "$eval_root/config/"
ln -s "$program_dir/fixtures" "$eval_root/config/fixtures"

cd "$eval_root"
PROMPTFOO_CONFIG_DIR="$eval_root/state" \
PROMPTFOO_DISABLE_TELEMETRY=1 \
  "$eval_root/node_modules/.bin/promptfoo" eval \
  -c "config/$config_name" \
  --no-cache \
  --no-share \
  --no-progress-bar \
  --no-table \
  -o "$output_path"
