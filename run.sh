#!/bin/sh
# 実機試験の入口。周を数え、結果を表示し、返却フォルダ runtime/return/<session>/ を作る。
# 試験本体は test_126_retained.sh --until-target のまま（necroprobe/field_session.py が1周ごとに呼ぶ）。
set -eu
cd "$(dirname "$0")"
exec python3 -m necroprobe.field_session "$@"
