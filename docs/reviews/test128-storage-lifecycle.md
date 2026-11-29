# TEST128 原本引渡し・保存整理のレビュー

更新: 2026-11-29（日本時間）。CODE2c6830a / build2002が現行。新製品・actualRed・IPAは未作成。256件案は利用者指摘で撤回し未配布。

初回freshレビュー: design=P0なし/P1未完catalog無制限1件、coverage=P0なし/P1 seen128とfresh-process墓標試験2件、safety=P0 host全ancestor/index耐久化1件/P1隔離後content再検査1件。製品編集・試験は行っていない。環境切断時の記録を本文から復元し、失われた私的ファイルが現在存在するとは扱わない。

計画第2版は全ancestor directory入口・manifest/index/journal厳密fsync、one-active129MiB catalogと未認可scratchだけの失効整理、隔離後unlink直前全SHA/mode/ctime/fstat・全cooperative writer排除、seen保持/restart_required、process A→B全開始profile/未作成消費next UUID/corrupt墓標/pendingjournal試験を明記した。fresh指摘担当の差分再確認待ち。wire契約は別担当が固定中。P0閉鎖とactualMac Redの前にnative製品GOを出さない。
