# TEST126 build3009 固定公開の証拠

2026-11-29（UTC）。上限128を維持し、全原本をiSHの圧縮控えへ耐久保存・照合後、LoopCtrlの重複保存分を整理する候補を公開した。256への拡張案は撤回済みで未配布。整理は通常試験の開始前と正常停止・回収後だけ。実機の引渡し・商品到達・周回・速度・メモリは未受入。

- CODE: `42dfb839153e21f326fb4cb311fc52c873aae61f`
- 実ビルドCI: [46285467774](https://github.com/shuhei0720/necrogold-automation/actions/runs/46285467774)、run9 / app3009。
- SOURCE: `9fabe1192202259dccb40e95f8b3a5696503f579`。CODEから指定Markdown5件だけ変更、他1324blob/mode/type一致。公式ZIP全1329blobのbytes・Git実行bit・CRC・unique全1364membersを照合。
- 固定tag: `test126-build3009`、上記SOURCEへのlightweight tag。新規release ID462533193、公開prerelease。
- 公開CI: [46290281655](https://github.com/shuhei0720/necrogold-automation/actions/runs/46290281655)、delivery commit `d1e8cf2078829e8a952ef8e8a6dd4c068bb5f79f`、単独publish job成功。

## 固定ファイル

| ファイル | asset ID | bytes | SHA256 |
| --- | --- | ---: | --- |
| [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3009/LoopCtrl.ipa) | 809248343 | 18,797,268 | `15270b8f98d5359bb1f4e55b6df833aae25120d81ce04308c44d61c2b04f4ffe` |
| [source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3009/source.zip) | 809248346 | 11,236,232 | `7c4c724e734cbc54c4d0d2df7f71da44c4fcf47d5bef8e736f8c9b4bc5425437` |
| [SHA256SUMS.txt](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3009/SHA256SUMS.txt) | 809248345 | 156 | `c00c4d3fb2b3378ef4d24fbf3f3ac5f5f9ce7534b7c6c9dbd82b19839cf0b156` |

三assetすべて固定URLから認証なしで全GETし、size/SHA/GitHub digestとZIP CRC・unique名を確認した。公開IPAはCI原本、公開sourceは全Git照合した公式codeload ZIPと全bytes一致。再ビルド、既存assetの上書き、既存tagの更新はしていない。

読取五項目照合のverification SHA: `d7f61fc255b019967bb2caa47fecfc06cbf5d97839f60ce4093a475707338cbc`。公式SOURCE全照合proof SHA: `41c341c2db8760243c5acf458e32d377d98d4169c6059cb8f1817b346ae0a799`。公開後の全取得proof SHA: `c8a903647acb5df88dc965bcad0c18519de1884fe5a35e1641c360e444f687be`。元3artifact・actual compiler/profile3・全9MachO・native37は[検証記録](test128-storage-lifecycle.md)を参照。

## 実機で次に行うこと

LoopCtrlは削除せずIPAを上書きし、再起動してRunningと起動準備完了を確認する。通常オールゾーン1-1をポーズにし、固定sourceをiSHのHOME内へ取得・全体SHA検証・展開して `sh test_126_managed.sh --until-target` を使う。初回もリスタートする。iSHのフォルダーマウントは使わない。

ペアリングは `~/.loopctrl/token.json`、原本控えは `~/.necroprobe/storage-handover/`、通常の回収ZIPは実行したsource内の `runtime/` にある。iSHと控えを保持する。未回収があれば通常回収と整理を終えて停止し、通常試験は次回の同じ管理付きコマンドで開始する。ゲームC/R12/canonical Ringは前配布から維持した。ソフトウェア合格と固定公開は、実機成功を意味しない。
