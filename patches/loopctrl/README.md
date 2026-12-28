# LoopCtrlへの変更

公式のLoopCtrl（版とcommitは [product-identity.json](../../release/product-identity.json) の `upstream`）に2段の変更を当てる。制御の決まりは[契約](../../docs/contracts/native-control.md)、検査の一覧は[試験](../../docs/testing.md)。

| 段 | 入っている物 | 当てる道具 |
| --- | --- | --- |
| NG-G1 | `screenshot` に `geometry: "image_size_v1"` を付けた時、取得した画像自身の寸法で出力する（3ファイル、`ngg1.patch`） | `apply_patch.py`（元と後のSHA-256を確かめる） |
| NG-G2 | 端末内の制御と画面。`ngg2/`（C・Swift・Objective-C）と、既存ファイルへの差し込み（`ngg2.patch`） | `apply_ngg2.py`（`ngg2-manifest.json` の全SHA-256と一致した時だけ） |

```sh
python3 patches/loopctrl/apply_patch.py /path/to/LoopCtrl
python3 patches/loopctrl/apply_ngg2.py /path/to/LoopCtrl
python3 patches/loopctrl/check_ngg2.py /path/to/LoopCtrl /tmp/ngg2-checks
python3 -m unittest discover -s patches/loopctrl -p 'test_*.py'
```

- 不一致・欠け・二重の適用は、書き換える前に止まる。途中で失敗したら、入れたファイルを戻す。
- `ngg2/` か差し込みを変えたら、NG-G1だけを当てた別の写しで `python3 patches/loopctrl/apply_ngg2.py --seal /path/to/ngg1-checkout` を行い、`ngg2-manifest.json` の差も見る。CIは封印を作らない。
- できること（`necrogold_native_*`）は `RPCMethod.capabilityTags` に書く。`verify_package.py` の `capability_tags` が、全部を1つの決まりで確かめる。
- `ngg2_*_tests.*`・`ngg2_*fixture*`・`check_*.py`・`screens/` は検査用で、IPAには入らない（`verify_package.py` が確かめる）。`mac-cases.json` は、macOSで走らせる場合の一覧。
- 取得と入力の時刻は端末の単調時計で、画面の生成やゲームの受付の時刻ではない。

## ライセンス

LoopCtrlの原ソースはApache-2.0。[LICENSE](LICENSE-LoopCtrl.txt) と [NOTICE](NOTICE-LoopCtrl.md) を保持し、変更したファイルを明記する。第三者の部品の通知は上流のパッケージ処理を保持する。
