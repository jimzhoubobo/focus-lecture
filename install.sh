#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
  echo '需要原生 arm64 macOS，请检查芯片与 Rosetta 设置。' >&2
  exit 1
fi
echo "macOS $(sw_vers -productVersion) | $(($(sysctl -n hw.memsize)/1073741824)) GiB RAM"
df -h .
for tool in uv ffmpeg whisper-cli; do
  if ! command -v "$tool" >/dev/null; then
    echo '缺少依赖。请先执行 brew install uv ffmpeg whisper-cpp' >&2
    exit 1
  fi
done
for name in server dub mt tts; do
  envdir=".venv-$name"
  python=3.12
  if [[ $name == server ]]; then envdir=.venv; python=3.11; fi
  if [[ ! -x "$envdir/bin/python" ]]; then uv venv --python "$python" "$envdir"; fi
  "$envdir/bin/python" -c 'import sys,platform; sys.exit(platform.machine()!="arm64" or sys.version_info[:2]!=tuple(map(int,sys.argv[1].split("."))))' "$python" ||
    { echo "$envdir 需要 arm64 Python $python，请检查现有环境"; exit 1; }
  uv pip install --python "$envdir/bin/python" -r "requirements/$name.txt"
  uv pip check --python "$envdir/bin/python"
done
.venv/bin/python scripts/models.py
.venv-dub/bin/python tests/source_test.py
.venv/bin/python tests/translation_test.py
echo "基础安装完成。运行 .venv/bin/python scripts/smoke.py 验证推理。Chrome 扩展目录为 $PWD/extension"
