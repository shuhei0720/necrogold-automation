# 最新状態

更新: 2026-11-30（日本時間）。TEST126/build4003、CODE `241de5e`、CI `46401080664/#3`。[計画](plans/test130-compressed-handover.md)・[検証](reviews/test130-compressed-handover.md)。固定公開・匿名全GET照合済み。

最新作業: [TEST131](plans/test131-log-retention.md)で今回/未回収を保持し、公開済み過去内部ログを整理する。過去全原本の追加コピーを通常開始から外す。旧4003の意味Redを実Macで確認、実装/関連検証・新IPAは進行中。[記録](reviews/test131-log-retention.md)。実機改善は未受入。

実測64KiB/約0.30秒・RAW圧縮率17.1％・fresh46秒を受け、圧縮まとめ読みと残期限管理、未確定巻level1を追加。完成済みの控えを再利用し、全SHA/CRC/mode/fsync・削除前fresh・UNKNOWN同proof status-onlyを保持。

[IPA](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa)・[完全source](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/source.zip)。入口は `sh test_126_managed.sh --until-target`。

host11/実Py3.9の99/新native10＋旧90、実IPA/profile3/全9MachOを照合。native37は3変更34保持、C/R1240/Ring15・binary/初回RSは不変。実機の速度・引渡し完了・通常周回は未受入。[再発記録](fix-records.md)。

SOURCE49c0e53、release463244997、publisher46405076945。IPA/source/SHA表の元bytes・digest・CRCとtag一致を確認。
