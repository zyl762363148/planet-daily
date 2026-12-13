#!/usr/bin/env bash
# 行星日报 · 本地与 CI 共用的检查入口
# 用法：bash ci/sanity.sh   （可用 PYTHON=python3.11 指定解释器）
set -euo pipefail

cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"

echo "==> Python: $($PYTHON -V 2>&1)"
echo "==> 编译 backend/"
"$PYTHON" -m compileall -q backend

echo "==> 校验 backend/ 下的 JSON"
"$PYTHON" - <<'PY'
import glob, json
files = sorted(glob.glob('backend/*.json'))
for path in files:
    with open(path, encoding='utf-8') as fh:
        json.load(fh)
print(f'{len(files)} JSON files OK')
PY

echo "==> Shell 语法检查"
bash -n build.sh setup_tts.sh backend/run_generate.sh ci/sanity.sh

echo "==> 离线回归测试"
"$PYTHON" -m unittest discover -s tests -p 'test_*.py'

echo "==> sanity OK"
