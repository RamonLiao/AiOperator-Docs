#!/bin/bash
# 重產規格 docs 站並在本機開啟：bash build-spec/serve-site.sh [port]
# 為什麼不直接 open index.html：macOS 只授權瀏覽器讀被打開的那一個檔，
# ~/Documents 底下的 assets/ 會被擋，頁面就沒有樣式。走 http 就沒這問題。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PORT="${1:-8765}"
cd "$HERE"   # 不站在 site/ 裡建置：build 會刪掉重建 site/
python3 "$HERE/build_site.py"
cd "$HERE/../site"
echo "→ http://localhost:$PORT  （Ctrl+C 停止）"
(sleep 1 && open "http://localhost:$PORT/index.html") &
exec python3 -m http.server "$PORT" --bind 127.0.0.1
