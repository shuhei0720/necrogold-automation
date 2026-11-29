#!/bin/sh
# Explicit full-original custody before/after the unchanged TEST126 entry.
set -eu
if [ "$#" -gt 3 ]; then
    echo 'TEST-126管理: 引数が多すぎます。' >&2
    exit 2
fi
recovery_requested=0
until_requested=0
python_crypto=0
for option in "$@"; do
    case "$option" in
        --recovery) recovery_requested=1 ;;
        --until-target) until_requested=1 ;;
        --python-crypto) python_crypto=1 ;;
        *) echo 'TEST-126管理: 未対応の引数です。' >&2; exit 2 ;;
    esac
done
if [ "$recovery_requested" -eq 1 ] && [ "$until_requested" -eq 1 ]; then
    echo 'TEST-126管理: 通常実行と回収を同時には指定できません。' >&2
    exit 2
fi
cd "$(dirname "$0")"
if ! version=$(python3 -m necroprobe.evidence_handover --check); then
    echo 'TEST-126管理: 引渡し機能を確認できません。' >&2
    exit 2
fi
if [ "$version" != 'native-storage-handover-v1 / 1.98.16-ngg2' ]; then
    echo 'TEST-126管理: 引渡し機能の版が一致しません。' >&2
    exit 2
fi
if ! version=$(python3 -m necroprobe.test126 --check); then
    echo 'TEST-126管理: 通常試験を確認できません。' >&2
    exit 2
fi
if [ "$version" != 'native-device-failures-trial-v126 / 1.98.16-ngg2' ]; then
    echo 'TEST-126管理: 通常試験の版が一致しません。' >&2
    exit 2
fi
if [ ! -r /dev/location ]; then
    echo 'TEST-126管理: /dev/locationを読めません。' >&2
    exit 2
fi
cat /dev/location >/dev/null 2>/dev/null &
keeper=$!
current_pid=
cleanup() {
    kill "$keeper" 2>/dev/null || true
}
stop_child() {
    trap '' INT TERM
    if [ -n "$current_pid" ]; then
        kill -TERM "$current_pid" 2>/dev/null || true
        wait "$current_pid" 2>/dev/null || true
    fi
    echo '処理を停止しました。原本と控えを保持しています。'
    exit 130
}
trap cleanup 0
trap stop_child INT TERM
sleep 1
if ! kill -0 "$keeper" 2>/dev/null; then
    echo 'TEST-126管理: 継続用プロセスを開始できません。' >&2
    exit 2
fi
run_child() {
    "$@" &
    current_pid=$!
    child_result=0
    wait "$current_pid" || child_result=$?
    current_pid=
    return "$child_result"
}
handover() {
    if [ "$python_crypto" -eq 1 ]; then
        run_child python3 -m necroprobe.evidence_handover --handover-and-reclaim --python-crypto
    else
        run_child python3 -m necroprobe.evidence_handover --handover-and-reclaim
    fi
}
before=0
handover || before=$?
case "$before" in
    0) ;;
    3) echo '未回収の記録を通常の回収経路へ渡します。' ;;
    *) exit "$before" ;;
esac
normal_result=0
if [ "$before" -eq 3 ]; then
    if [ "$python_crypto" -eq 1 ]; then
        run_child sh ./test_126.sh --recovery --python-crypto || normal_result=$?
    else
        run_child sh ./test_126.sh --recovery || normal_result=$?
    fi
else
    run_child sh ./test_126.sh "$@" || normal_result=$?
fi
if [ "$normal_result" -ne 0 ]; then
    if [ "$before" -eq 3 ]; then
        echo '回収は未完了です。元の試験版と記録を保持してください。'
    fi
    exit "$normal_result"
fi
after=0
handover || after=$?
if [ "$before" -eq 3 ] && [ "$after" -eq 0 ]; then
    echo '回収と整理が完了しました。通常試験は次回の管理付きコマンドで開始してください。'
fi
exit "$after"
