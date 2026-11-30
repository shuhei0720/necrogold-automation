# TEST126 build3010 固定公開の証拠

2026-11-30（日本時間）。開始前・停止後の原本引渡しを限定修正した候補を公開した。64KiBごとの全兄弟読込を除き対象全file SHAを維持、inventory/chunkだけ8秒、同じ原本のfresh READY完了から200秒で再開・巻途中にも再確認する。上限128と原本・確定済み控え・UNKNOWN status-onlyを保持した。実機の引渡し完了・速度・商品到達・周回は未受入。

- CODE: `7fe396316c195d8a45130a770e97f7be33f85ff9`
- 実CI: [46342491715](https://github.com/shuhei0720/necrogold-automation/actions/runs/46342491715)、run10 / app3010。
- SOURCE: `924b1312c0d0692ee0a11fdf71c4c2b63e3e5cd8`。CODEからMarkdown5件だけ変更、他1327 blob/mode/type一致。公式ZIP全1332blobの完全bytes・Git実行bit・CRC・unique全1367members・commit commentを照合。
- 固定tag: `test126-build3010`、SOURCEへのlightweight tag。新規release ID462873650、公開prerelease。
- 公開CI: [46345927984](https://github.com/shuhei0720/necrogold-automation/actions/runs/46345927984)、delivery commit `38077c68b9c8156201357ddf4bf44fe55e0704d8`、単独publish job成功。

## 固定ファイル

| ファイル | asset ID | bytes | SHA256 |
| --- | --- | ---: | --- |
| [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/LoopCtrl.ipa) | 810905381 | 18,798,473 | `21c6ed6f937014ba7a2a6f240116a28a5837d95fdb86aeff75136dbd7cef6dc2` |
| [source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/source.zip) | 810905382 | 11,256,851 | `aef8dddb2fd72a993d4d3ff04c376285f147dc497542f50eaa176dc59c2a0216` |
| [SHA256SUMS.txt](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/SHA256SUMS.txt) | 810905379 | 156 | `0feac918689d1a75dba6553be7b680db5da2a7fc68ce48f8574c4a2dc3cc1bd5` |

固定URLから認証なしで三assetを全GETし、size/SHA/GitHub digestを照合した。両ZIPはCRC・unique名を確認。公開IPAは実CI原本、公開sourceは全Git照合した公式codeload ZIPと全bytes一致する。再ビルド、既存asset上書き、既存tag更新はない。

五項目verification SHA `83b7944f724234dbb7e529dea0476230321ac14a7ffc625ec235fd1ae203e958`。追加の実read7回probe SHA `403f098fbc98ed4b6f6aaa45879521903f71b8c2132505d61bbd60e434e8c830`。公式SOURCE全照合proof SHA `92cd2d1da879ab23c6ac22ad5e7c5b7f31cdaf691d0653080a5bf8044b8f9db5`。公開後全取得proof SHA `1c0066256c3189aa02ea563b4d1c6e12d5e4d9196553a25d47d84ce3bafd5214`。[検証記録](test129-handover-latency.md)。

## 次の実機

LoopCtrlは削除せず新IPAを上書きし、完全終了・再起動してRunningを確認する。通常オールゾーン1-1をポーズにし、固定sourceをiSHのHOME内へ取得・全体SHA検証・展開して `sh test_126_managed.sh --until-target` を使う。フォルダーマウントは使わない。新しいIPAとsourceの両方を使う。

ペアリングは `~/.loopctrl/token.json`、原本控えと途中記録は `~/.necroprobe/storage-handover/`。確定済みvolumeを再照合・再利用し、未完成分を取り直す。iSHと控えを保持する。初回の約4.9GiB自体の転送は残り、今回のソフトウェア検査を実機の短時間完了としない。引渡し完了から通常テストへ進み、商品確認→実RS→次周回を評価する。終了後は新しい実行source内の `runtime/test-126*.zip` 全run分を返却する。巨大な原本控えの全uploadは既定にしない。
