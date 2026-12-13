# TEST143 整理の記録（2026-12-13 日本時間）

[計画](../plans/test143-foundation.md)の3.1・3.2に従って、過去の版を出すための足場を消した記録。消したファイルは、整理の直前のコミット `132889d`（作業ブランチの履歴にあり、`main` へ反映した後は `main` からも辿れる）から取り出せる。例: `git show 132889d:patches/loopctrl/run_test131_host.py`。

計画ではこのコミットにタグ `archive/before-cleanup-2026-12-12` を付ける予定だったが、この作業環境からのタグのpushとGitHub APIでの参照作成はプロキシに拒否された（作業ブランチ以外へは書けない）。コミットIDで代える。履歴の文書から消したファイルへ張るリンクは `https://github.com/shuhei0720/necrogold-automation/blob/132889d/<パス>` を使う。

## 消したもの（263ファイル）

| 種類 | 件数 | 対象 |
| --- | ---: | --- |
| 直下の起動スクリプト | 120 | `test_010.sh`〜`test_125.sh`（116）、`test_126_managed.sh`、`start_probe.sh`、`recover_087.sh`、`evidence_088.sh` |
| 旧workflow | 11 | `ci.yml`・`docs.yml`・`release.yml` 以外の全部 |
| 旧CIのランナー | 72 | `patches/loopctrl/run_test*_host.py`（50）、`run_test*_python39.py`（21）、`tools/ci_host_local.py` |
| 旧CIのデータ | 4 | `patches/loopctrl/test111-fixture-exceptions.json`・`test112-…`・`test113-…`、`test116-spool-proof.json` |
| 旧CIの試験 | 40 | `patches/loopctrl/test_device_ci.py`・`test_device_ci081.py`〜`087.py`・`090.py`〜`117.py`（36）、`test_focused_ci.py`、`tests/test_log_retention131_source_ci.py`、`tests/test_handover130_source_ci.py`、`tests/test_managed_handover128.py` |
| 到達しない入口 | 16 | `necroprobe/test070.py`〜`test085.py`（どの試験・モジュールからもimportされないことを確認） |

製品の比較（`tools/release.py` の `product_rows` で `132889d` と整理後を比べた）: 製品ファイル564→343。削除222件（上の表の試験以外）、追加1件（`patches/loopctrl/source_checks.py`）、内容が変わった製品ファイル0件。native 37ファイル・G1/G2のpatch・manifest・`legacy/`・iSHの入口（`run.sh`・`test_126.sh`・`test_126_retained.sh`）・`diagnose_startup125.py` は1バイトも変わっていない。`necroprobe/` の変化は入口16本の削除だけ。

## 残したもの・移したもの

旧CIの試験50モジュール（416本）を1本ずつ実行し、開いたファイルを記録して分けた（Pythonのaudit hook）。消える足場だけを開く試験は消し、製品や残る道具を確かめている試験は残した。

| 検査 | 元の場所 | 今の場所 |
| --- | --- | --- |
| アプリが名乗る機能（capability）の封印と配布物の照合（`apply_ngg2.py`・`verify_package.py`・実物の `ngg2.patch`） | `test_device_ci118`〜`131` の Capability のクラス（77本） | 同じモジュールに残した（選択のクラスと補助だけ消した。残したクラスの本文は不変） |
| legacy保存の保護（登録してからdispatch、保守中だけのtimer guard、読み取り専用の例外3つ） | `run_test128_host.py` の `legacy_storage_coupling` | `patches/loopctrl/source_checks.py`（関数は不変）。`LegacyStorageCoupling128Tests`（2本）がそこから読む |
| 生成した数値の塊と `NG2Ring.c` の一致 | `test_device_ci105`〜`109` の試験の途中 | `patches/loopctrl/test_generated_constants.py`（塊の数字を1つ変えると不合格になることを確認） |
| iSHの入口113〜115の継承・capability・`--check`・`--recovery`・読み取り専用の診断（`tap` を拒否） | `test_device_ci113`〜`115` の入口の試験 | `tests/test_entry_inheritance113.py`（CPython 3.9.25で3本合格。起動スクリプトを読む文だけ外した） |

旧workflowが実行していたSwiftのcase 185件は、新しい `patches/loopctrl/mac-cases.json` の185件と集合として同じ。`release.yml` のmacOSのjobで5つのcheckerが実行し、実行したcase名を照合している（2026-12-13の試し運転で成功）。

起動スクリプトだけを対象にした試験メソッドは24本消した（`tests/test_client101.py` 1、`test_continuous_client118`〜`125` 各1、`test_native_connect.py` 1、`test_native_paged_results.py` 2、`test_native_publication069.py` 1、`test_native_results.py` 6、`test_native_walk.py` 1、`test_preflight.py` 2、`test_rpc_diagnostics.py` 2）。残るモジュールへのassertを含む5本は、起動スクリプトを読む文だけを外した（`test_client100`、`test_native_motion_references`、`test_native_recovery_results`、`test_continuous_client126` の代替パス、`test_preflight` は `test_042.sh` の9行目と同じ命令を直接書いた）。使われなくなったimportも消した。

## 確かめたこと

- 変えた・足した試験モジュール35個を `tools/regress.py` で基準と比べた（CPython 3.9.25／道具側3.13.9）。NEW（基準で合格→不合格）0行、FIXED（不合格→合格）0行。出た行は、メソッドを消した16モジュールと選択のクラスを消した11モジュールのINVENTORY、消した40モジュールのMISSING、新しい2モジュールのUNLISTEDだけ。その後 `--update-baseline` で記録した（414→376モジュール、4377→4000本、不合格の行を含むモジュール101→68）。
- 残したCapabilityのクラス・legacy保存の保護・生成した数値の試験（80本）は、ランナーとworkflowを消した後も全部合格。`tests/test_entry_inheritance113.py` の3本も合格。
- 製品のbytes: 上の「消したもの」の比較のとおり、変わった製品ファイル0件。
- `tools/check_docs.py`: 切れたリンク0。消える先へのリンク7本は、今の流れの説明は新しいworkflowへ、履歴は `132889d` のURLへ書き換えた。今の手順を説明する2行（`docs/development-flow.md` の9、`docs/testing.md` のnativeの確認）も新しい流れに直した。
- 全試験の比較（CIの `verdict`）は、このコミットのpushで確かめる。

## ブランチ（56本、`main` と作業中のブランチを除く）

作業ブランチの先端に含まれる9本: `work/p1-capture-probe`, `work/test125-startup-diagnostic`, `work/test125-startup-fix1`, `work/test126-start-admission`, `work/test126-startup-memory`, `work/test127-storage-admission`, `work/test128-storage-lifecycle`, `work/test130-handover-compressed`, `work/test131-log-retention`。

含まれない47本（先端・日付・自分のコミット数/変えたファイル数・先端の要旨）。公開済みReleaseを作ったworkflowの宣言、試験台のRed/Green、TEST138の調査で、製品への未取り込みの変更は `claude/tender-wozniak-gxl3mj` の試験の修正（`tests/test_native_goods113.py` の2行）だけ。これはコミット `7e6ea14` で取り込み済み（修正記録 FR-139-GOODS113-RESTYPE）。

| ブランチ | 先端 | 日付 | コミット/ファイル | 先端の要旨 |
| --- | --- | --- | --- | --- |
| `claude/tender-wozniak-gxl3mj` | `227e293fc2f5` | 2026-12-10 | 1/5 | Declare the cycle constructor types in the TEST113 goods fixture |
| `work/ci-game-probe-056` | `8d368278cdf7` | 2026-11-09 | 2/5 | Record actual self-window capture and key input on standard Mac CI |
| `work/test125-startup-publish` | `0f077edde609` | 2026-11-28 | 1/1 | Publish verified TEST125 startup source without rebuilding IPA |
| `work/test126-admission-publish` | `e34e4006eccd` | 2026-11-28 | 1/1 | ci: publish verified TEST126 admission source fix |
| `work/test126-spool-red` | `2ece9ba9c3f6` | 2026-11-28 | 1/3 | Measure TEST125 startup scan bounds before TEST126 change |
| `work/test128-publish-build3009` | `d1e8cf207882` | 2026-11-30 | 1/1 | Publish verified build3009 originals from frozen CODE and SOURCE |
| `work/test128-publish-build3010` | `38077c68b9c8` | 2026-11-30 | 1/1 | Publish verified build3010 original IPA and complete docs-only SOURCE |
| `work/test129-handover-latency-red` | `898347a91f20` | 2026-11-30 | 1/3 | Qualify build3009 sibling read amplification before the handover latency fix |
| `work/test130-publish-build4003` | `875fcdb74202` | 2026-11-30 | 1/1 | Publish only the verified build4003 IPA and complete source to a new fixed release |
| `work/test131-keep-diagnostic` | `969632b45023` | 2026-12-05 | 3/4 | test131: compare physical paths while preserving every original keep assertion |
| `work/test131-metadata-red` | `9236c8d9e7ff` | 2026-11-30 | 2/3 | test131: bind installed Ring kernel files to repository sources |
| `work/test131-publish-build5008` | `399b0b6bd22d` | 2026-12-05 | 1/1 | Publish verified build5008 artifacts at fixed release URLs |
| `work/test132-publish-build5010` | `aeb32738e9b8` | 2026-12-07 | 1/1 | Publish verified build5010 IPA and complete SOURCE without rebuilding |
| `work/test132-retention-scale` | `ba99802b09e7` | 2026-12-07 | 1/3 | Measure accepted retention recovery at 128 sources and 12885 procedural files |
| `work/test132-startup-red` | `3107bad715ab` | 2026-12-07 | 1/5 | Reproduce startup raster rereads and masked scan failure on immutable build5008 |
| `work/test133-publish-build5011` | `e6ede420bbc1` | 2026-12-07 | 1/1 | Publish verified build5011 read-only diagnostics and complete SOURCE without rebuild |
| `work/test133-retention-red` | `a6322271d179` | 2026-12-07 | 1/3 | test: expose three accepted-retention witness diagnostic failures on immutable build5010 |
| `work/test134-publish-build5012` | `3b0273f4ff50` | 2026-12-07 | 1/1 | Publish original verified build5012 IPA and complete source |
| `work/test134-retention-red` | `705c4053d7a0` | 2026-12-07 | 2/5 | Exercise old-volume descriptors in three accepted cleanup recovery states on build5011 |
| `work/test134-retention-volume-green` | `e9e2956be6a6` | 2026-12-07 | 1/2 | Verify fixed recovery on a real renumbered APFS volume seeded by the build5011 executable |
| `work/test135-publish-build5013` | `c30465125788` | 2026-12-07 | 1/1 | Publish original verified build5013 from its completed storage build |
| `work/test135-storage-green` | `57722cc51a2f` | 2026-12-07 | 2/5 | Run the archived host fixture with its executable permission restored |
| `work/test135-storage-red` | `271c22c87f1b` | 2026-12-07 | 1/2 | Reproduce file_diff_31 on an unchanged build5012 journal across APFS remount |
| `work/test136-publish-build5015` | `0078bf86feef` | 2026-12-07 | 1/1 | Publish verified original build5015 from its completed storage build |
| `work/test136-race-fixture` | `ab6e75ba1f42` | 2026-12-07 | 4/5 | Require old fixture to expose the exact-target pre-unlink data loss |
| `work/test136-race-green` | `9d6e5382784a` | 2026-12-07 | 2/5 | Verify both remount races through public startup on repaired 5ab31a94c6d29f0c33610fcf25f4b |
| `work/test136-race-green-b5015` | `16c6eba9a447` | 2026-12-07 | 2/5 | Verify both remount races through public startup on repaired 8ae86b74ab3f27593b52d158805a6 |
| `work/test136-race-red` | `ab7493688f5e` | 2026-12-07 | 1/5 | Reproduce two APFS mutation windows through normal startup in build 5013 |
| `work/test137-publish-build5016` | `249549cbf75f` | 2026-12-07 | 1/1 | Publish verified original build5016 from its completed storage build |
| `work/test137-recovery-green` | `c8f0454e5f05` | 2026-12-07 | 5/8 | Verify a stable metadata failure from a fresh process retains all bytes and reports stage |
| `work/test137-recovery-on-3d3cfc97` | `b22de1d6647f` | 2026-12-07 | 6/8 | Verify exact candidate public storage recovery using two linked published sessions |
| `work/test137-recovery-red` | `f9adf4a08d08` | 2026-12-07 | 3/3 | Verify a stable metadata failure from a fresh process retains all bytes and reports stage |
| `work/test138-drift-check-red` | `cac565894dff` | 2026-12-07 | 2/4 | Verify changed bytes and partial cleanup across the existing captured mask |
| `work/test138-held-readback-final` | `855ea81660ef` | 2026-12-07 | 4/5 | Check exact build5017 on same and remounted APFS through held timestamp boundaries |
| `work/test138-held-readback-green` | `5bc1aa334e43` | 2026-12-07 | 3/5 | Verify live held member changes with same and remounted storage at two cut points |
| `work/test138-held-readback-red` | `57908a93bb85` | 2026-12-07 | 2/5 | Resolve APFS mountpoints before matching hdiutil output |
| `work/test138-partial-drift` | `6abec2c2a0d6` | 2026-12-09 | 6/7 | Record independent review and R138-01 verification for the build5017 candidate |
| `work/test138-provisional-6f0905aa` | `91895e45df9e` | 2026-12-07 | 1/2 | Test candidate for same-device authenticated survivor recovery |
| `work/test138-public-green-209c1a62` | `5a940d26e670` | 2026-12-07 | 3/4 | Verify final cold starts with authenticated disposal and actual preservation counts |
| `work/test138-public-green-91895e45` | `6f1f61b60fd7` | 2026-12-07 | 3/4 | Verify final cold starts with authenticated disposal and actual preservation counts |
| `work/test138-publish-build5017` | `b240004ab50e` | 2026-12-09 | 1/2 | Publish verified original build5017 from its completed storage build |
| `work/test138-same-device-spool-preflight` | `6118c3fd0b98` | 2026-12-07 | 2/4 | Restore execute permission on temporary host-fixture copy |
| `work/test139-publish-build5019` | `e2f94d3442f6` | 2026-12-10 | 1/2 | Publish verified original build5019 from its completed TEST139 build |
| `work/test139-publish-tag5019` | `137aba555837` | 2026-12-10 | 1/2 | Publish verified build5019 under the TEST139 release tag |
| `work/test140-publish-tag5020` | `42769ed80171` | 2026-12-10 | 1/2 | Publish verified build5020 under the TEST140 release tag |
| `work/test141-publish-tag5021` | `754f876120a1` | 2026-12-11 | 1/2 | Publish verified build5021 under the TEST141 release tag |
| `work/test142-publish-tag5025` | `f5b456879d4d` | 2026-12-11 | 1/2 | Publish verified build5025 under the TEST142 release tag |

結果（2026-12-13 03:17 JST）:

- `main` を `29dadef` から `9bd6f06`（整理と記録の道具を含む作業ブランチの先端）へfast-forwardした。以後の幹は `main`。
- ブランチの削除とタグのpushは、この作業環境のgitの中継で切断され、実行できなかった（`work/test125-startup-diagnostic` の削除と `archive/before-cleanup-2026-12-12` のpushで確認。前日はタグのpushがHTTP 403、GitHub APIでの参照作成も拒否）。
- 計画3.1に従い、タグを作れない含まれない47本は消していない。含まれる9本は `main` に含まれるので消してよいが、ここからは消せない。
- 消す場合は、pushできる手元のgitで、上の表のとおり含まれない47本に `archive/<ブランチ名>` のタグを付けてpushしてから消す。含まれる9本はそのまま消せる（GitHubのブランチ一覧の画面からも消せる）。作業中の `claude/magical-mendel-gxjrhk` は消さない。

## AGENTS・開発フローの新旧の対応（2026-12-13 確認）

整理の前（1accf53）と今のAGENTS・`docs/development-flow.md`・`docs/context.md`・`docs/rules/testing.md` を行単位で比べ、消えた行・変わった行の行き先を確かめた。今も有効なユーザー指示で落ちたものは無い。

| 文書 | 整理の前の文 | 今 |
| --- | --- | --- |
| AGENTS | 保存先は既承認branch `work/p1-capture-probe` | `main`（作業branchから区切りごとに反映）。2026-12-12のユーザー承認「mainにプッシュしてよし」。受領ZIPの非公開の保管先を追記 |
| AGENTS | フルCIは節目・大きな構造変更・広い影響の根拠がある場合に選ぶ | Pythonの全試験はpushごとのCIが自動で基準と比べる（過去の修正を壊さないことを毎回確かめる。ユーザーの手間・課金は増えない標準runner）。macOSのSwift合成試験/ビルドは従来どおり配布の試し運転と節目だけ。2026-12-13の「開発フローの最適化」の指示による変更で、通常修正のために手でCIを起動しない点は同じ |
| AGENTS | （追加のみ） | 使用量とモデルの使い分け（2026-12-13）、配布の手順（prepare→試し運転→approve）、実機の入口 `sh run.sh` と返却フォルダ |
| 開発フロー 一般化優先の9 | CIの前に手元で同じ照合（前版比較・CIが選ぶ試験の一覧・`tools/ci_host_local.py`）を通す | 手元は変えた部分を `tools/regress.py` で基準と比べ、全試験はpush後のCI。旧規則の試験を製品コアで走らせる確認は残した。消した道具は整理で消したworkflow専用 |
| 開発フロー 検査の選び方 | フルCI・大規模合成試験は節目だけ。短いCI経路が未整備なら運用済みと書かない | Pythonの全試験（pushごと・自動）と、Swiftの合成試験・macOSのビルド（配布の試し運転・手動のnative workflow）の2行に分けた。短い経路を整備したので「未整備」の文は不要 |
| 試験の規則 | 3.9の確認はPython3.9限定CI | 同じ規則のまま、入口を新しいCI（`tests/` を固定のCPython 3.9.25で全件）に変えた |
| 索引 | 入力予約・地形の行に版ごとの試験ファイルを列挙 | `rg` で選ぶ書き方に変え、列挙を消した（初期読込量を減らす）。修正前の照合の行は系統別索引を先に引く形で残した |

一般化優先（2026-12-11）、修正記録表の照合、TEST061後の短い反復、影響範囲での検証の選択、時間の上限なし、Red→Green、保存と返却、実機試験の依頼の形の各指示は、文面を変えていない。

