#!/bin/sh
# Published past native logs are retired; this campaign and result ZIPs remain.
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
if ! version=$(python3 -m necroprobe.log_retention --check); then
    echo 'TEST-126管理: ログ整理機能を確認できません。' >&2
    exit 2
fi
if [ "$version" != 'native-storage-retention-v131 / 1.98.16-ngg2' ]; then
    echo 'TEST-126管理: ログ整理機能の版が一致しません。' >&2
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
    echo '処理を停止しました。今回と未回収の記録・保存済みZIPを保持しています。'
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
retention() {
    stage=$1
    set -- "$stage"
    if [ "$stage" = '--before' ]; then
        if [ "$recovery_requested" -eq 1 ]; then set -- "$@" --recovery; fi
        if [ "$until_requested" -eq 1 ]; then set -- "$@" --until-target; fi
    fi
    if [ "$python_crypto" -eq 1 ]; then set -- "$@" --python-crypto; fi
    run_child python3 -m necroprobe.log_retention "$@"
}
before=0
retention --before || before=$?
case "$before" in
    0) ;;
    3) echo '未回収の記録を回収します。今回は新しいゲームを開始しません。' ;;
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
    echo '回収は未完了です。今回と未回収の記録を保持しています。'
    exit "$normal_result"
fi
after=0
retention --after || after=$?
if [ "$before" -eq 3 ] && [ "$after" -eq 0 ]; then
    echo '回収と整理が完了しました。通常試験は次回の管理付きコマンドで開始してください。'
fi
exit "$after"
