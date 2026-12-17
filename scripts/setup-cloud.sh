#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$PWD/.cache}"
ready() {
  command -v python3 && python3 -c "import ensurepip" && command -v pandoc &&
    (command -v soffice || command -v libreoffice) &&
    command -v pdffonts && command -v pdftoppm &&
    fc-match -f '%{family}' 'Noto Sans CJK SC' | grep -q 'Noto Sans CJK SC'
}
if ! ready >/dev/null 2>&1; then
  admin=()
  if (( EUID )); then
    command -v sudo >/dev/null || { echo "请使用带 sudo 的 Debian/Ubuntu 环境，或预装 README 中的系统依赖"; exit 1; }
    admin=(sudo)
  fi
  "${admin[@]}" apt-get update
  "${admin[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3 python3-venv pandoc libreoffice-writer libreoffice-math fontconfig \
    fonts-noto-cjk fonts-liberation fonts-dejavu-core poppler-utils
fi
ready
if [[ -x .venv/bin/python ]]; then
  source .venv/bin/activate
elif ! python3 -m pip install --dry-run --no-index -r requirements.txt >/dev/null 2>&1; then
  python3 -m venv .venv
  source .venv/bin/activate
fi
if [[ -x .venv/bin/python ]]; then
  python3 -m pip install -r requirements.txt
fi
python3 -c 'import docx,lxml,pypdf; print(docx.__version__,lxml.__version__,pypdf.__version__)'
pandoc --version | sed -n "1p"
"$(command -v soffice || command -v libreoffice)" --version
