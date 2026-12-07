# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

AIの初期入口は約177KBから16KiB以内へ整理し、旧文書を完全保存しました。実記録評価器は実機の失敗と模擬試験の成功を区別します。Macの実ゲーム本体は未導入・未実施です。

## TEST133: 整理停止の対象・属性を読む診断（TEST126 build5011）

19:42のbuild5010実機画面で `recovery_scan_failed_invalid_retention_changed` を確認しました。これは保存済みの計画と現在の属性の不一致で停止したことを示しますが、どの対象・属性かはまだ不明です。今回の版は、元フォルダ・隔離フォルダ・残存ファイルと、変わった項目を表示する**診断用**です。整理の修復完了やゲーム開始の成功を示す版ではありません。[計画](docs/plans/test133-retention-witness-diagnostic.md)・[検証](docs/reviews/test133-retention-witness-diagnostic.md)。

検査結果: host11・実Python3.9の52・native151成功。配布物照合: 原IPA・全1375source/native37/profile3/全9Mach-O照合済み。固定公開: 固定公開・匿名全GET照合済み。CODE `3cbb04c0c571f9709d47cfbd541b68f4d0f0932d` / CI `47807010217/#11`、build5011。完全sourceはこのCODEから文書4件だけを更新した直接子として配布し、正確なsource ID・SHA・公開後の照合結果は最新statusへ記録します。

[診断用IPA](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5011/LoopCtrl.ipa)・[完全source](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5011/source.zip)・[SHA表](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5011/SHA256SUMS.txt)。LoopCtrlの **Stop Server→SideStoreでIPAを上書き→LoopCtrlを完全終了→開き直してStart Server** の順で更新し、いつものVPNを使ってください。

診断は、すでに取得済みの `~/necro-test132-build5010/` から行えます。clientモジュールと `test_126_retained.sh` は5010と同じbytesです。次のコマンドは読取専用prepareだけを送信し、新しい整理要求・権限要求・ゲーム開始を送信しません。起動時の既存回復で止まった状態を、最長30秒だけ照会します。今回の診断では通常周回用shellを実行せず、既存フォルダへ以下を貼り付けてください。

```sh
cd "$HOME"/necro-test132-build5010/necrogold-automation-* && python3 -B - <<'PY'
"""Read the cached startup state; no cleanup, authorization prompt or game call."""
import re
import time
import uuid
from pathlib import Path
from necroprobe import native_cycle as cycle
from necroprobe.log_retention import RetentionClient
from necroprobe.protocol import HttpTransport, load_pairing
from necroprobe.crypto import Crypto
from necroprobe.deadlines import OwnedRpcTimer
from necroprobe.validation import ProbeError

try:
    with OwnedRpcTimer() as timer:
        key, token = load_pairing(Path.home()/'.loopctrl/token.json')
        client = RetentionClient(HttpTransport(), key, token, timeout=2,
            crypto=Crypto(native=False), deadline_owner=timer)
        run_id = uuid.uuid4().hex
        deadline = time.monotonic_ns() + 30_000_000_000
        print('保存記録の状態だけを確認します。', flush=True)
        while time.monotonic_ns() < deadline:
            value = cycle._call(client, cycle.IRREGULAR_PROTOCOL.query,
                dict(run_id=run_id, mode='prepare', request_authorization=False),
                deadline=deadline)
            state = cycle.prepare(value, run_id, protocol_spec=cycle.IRREGULAR_PROTOCOL)
            if state['recovery_scan'] == 'pending':
                time.sleep(.5)
                continue
            print('状態:', state['recovery_scan'])
            print('理由:', state['reason'])
            match = re.fullmatch(r'recovery_scan_failed_invalid_retention_(active|quarantine|file)_diff_([0-9a-f]{2})', state['reason'])
            if match:
                kind, text = match.groups()
                mask = int(text, 16)
                labels = ('保存先のデバイス番号', 'inode（識別番号）', '権限', 'サイズ',
                    '変更時刻の秒', '変更時刻の細部', '所有者', 'リンク数')
                print('対象:', {'active':'元フォルダ','quarantine':'隔離フォルダ','file':'残存ファイル'}[kind])
                print('差異:', '、'.join(name for bit,name in enumerate(labels) if mask & (1 << bit)) or '数値項目では特定できない全属性の不一致')
            print('この表示を送ってください。')
            break
        else:
            print('まだ確認中です。30秒で状態照会を終了しました。')
except ProbeError as error:
    print('状態照会:', error.code, getattr(error, 'rpc_code', ''))
except Exception:
    print('状態照会を完了できませんでした。')
PY
```

表示された「状態・理由・対象・差異」が見える画面を返してください。30秒で「まだ確認中」と出た場合も、その画面を返してください。診断結果を基に、publicationと元の計画へ結び付く回復方法を決めます。現在の記録・未回収・不明と保存済みZIPを保持し、差異を無視して削除する処理は加えていません。

以前の通常周回手順は[公開5010 sourceのREADME](https://github.com/shuhei0720/necrogold-automation/blob/5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6/README.md)へ保存されています。今回は上の状態照会結果を確認します。

## 旧TEST126 build4003: 圧縮まとめ読み

実機の診断で64KiB受信に約0.30秒、RAWは約17.1％へ圧縮できること、原本の再確認に46秒かかることを確認しました。最大1MiBを圧縮してまとめて送り、圧縮できないデータも最大256KiBずつ返します。画像転送はnativeの残り期限を使い、正常前進中の固定200秒全再確認を省きます。新しい控えの圧縮処理もlevel1へ軽くしました。

確定済みの控えはそのまま再利用します。元画像の全SHA、控えのCRC/SHA・mode・fsync、全巻照合、削除前のfresh原本確認、UNKNOWNの同proof status-onlyは維持します。通常のゲーム操作・商品判定・初回リスタートと上限128も保持します。

- [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa) を上書きし、完全終了して再起動します。
- [完全source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/source.zip) の入口は `sh test_126_managed.sh --until-target`。
- 控えはiSHの `~/.necroprobe/storage-handover/` に保持します。[追加契約](docs/contracts/storage-handover130.md)・[検証記録](docs/reviews/test130-compressed-handover.md)。

CODE241de5e / 実CI46401080664/#3、host11・実Python3.9の99・新native10＋旧90が合格。実IPA・全1352 Git blob・native37の3変更34保持・実compiler/profile3・全9MachOを五項目照合しました。照合SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`。実機の所要時間・引渡し完了・商品到達・周回は更新後に確認します。

## 読み始める場所

- 利用者: [最新状態](docs/status.md)、[実機試験と履歴](docs/device-tests/README.md)。iSHのCLIで実行し、別試験や旧操作サイトを同時に使いません。
- 開発者/AI: [作業指示](AGENTS.md)、[作業別の索引](docs/context.md)、[要件正本](docs/requirements/necrogold.md)。過去の台帳全体を常時読込しません。
- 開発工程: [ユーザー指定の8工程](docs/development-flow.md)、[今回の整理計画](docs/plans/context-refactor.md)。
- 実装・試験: [native契約](docs/contracts/native-control.md)、[試験の実行と証明範囲](docs/testing.md)、[取得元パッチ](patches/loopctrl/README.md)、[軽量iSHクライアント](necroprobe/native_walk.py)。

## 守る要件

初回もポーズからリスタートして開始し、起動時のOptions操作を避けます。初版は開幕に部分金壁を含めて見える回を対象とし、見えない回は「開幕対象外」と記録します。未観測の商品を対象なしと判断せず、木/鉄扉や各方向の入口を通って確認します。候補を保持し、入力や通信の結果が不明なまま再送しません。

毎拍歩行、人より速い処理、指輪の未知評価・通知、自動周回、長時間耐久は、実機の証拠を伴って受け入れます。詳細の正本は [要件](docs/requirements/necrogold.md) です。

## 保存資料

`legacy/r12/` の40ファイルは [元manifest](docs/r12-source-manifest.json) のまま保存しています。`analysis/` は提供動画の出典・計測・ラベル、`docs/device-tests/` は版ごとの計画・結果です。生動画・実行ZIP・秘密値はGitへ追加しません。[整理前の4文書](docs/archive/context-pre-refactor/README.md) から以前の説明を完全に確認できます。

既存の第三者ライセンスは [保存文書](legacy/r12/LICENSE-LoopCtrl.txt) を参照してください。プロジェクト全体へ新しいライセンスを付与する判断はしていません。

TEST132公開記録: SOURCE `5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6`、release472047128。IPA・完全source・SHA表の固定3assetを全取得し、原本全bytes/SHA/CRCを照合しました。実機受入は未確認です。

TEST133公開記録: SOURCE `9e61245ebcc970f5e26cf978131fe185d4f1a5a5`、release472202158。固定3assetを全取得し原本全bytes/SHA/CRCと照合済み。診断の実機fieldと整理修復は未確認です。
