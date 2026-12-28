# 検証の入口と証明範囲

配布版と実機結果は[status](status.md)、件数とcommitは[台帳](device-tests/README.md)、守る決まりは[制御契約](contracts/native-control.md)、受入は[要件](requirements/necrogold.md)、選び方は[試験のルール](rules/testing.md)。

検査は「今の決まり」ごとに1か所に置く。決まりを変えたら、その決まりの検査を書き換える。前の決まりのための検査や、前の決まりを残した写しは作らない（TEST178で整理。整理前の検査はタグ `test177-build5062`）。

| 層 | 入口 | 確かめること・限界 |
| --- | --- | --- |
| 制御の決まり | `tests/test_rule_*.py`（契約16節の表） | 製品のCを模擬の世界（`tests/native_world.py`・`native_levels.py`・`native_case.py`）で動かす。画像も時計も作り物。`test_rule_faults.py` は、Cの1行を壊すとほかの検査が気づくことを確かめる |
| 画像の読み | `tests/test_native_perception.py`・`test_native_raster.py`・`test_rule_picture.py`・`test_rule_price.py` | Cの読みを、別に書いたPythonの読み（`necroprobe/gold_scan.py`・`shop_navigation.py`・`beat_sync.py`・`target_assessment.py`）と比べる |
| 受領した全画像 | `tools/real_corpus.py`・`goods_corpus.py`・`crack_corpus.py` | 確認済みのラベル（`tests/data/`）との逆転が0件。画像はGit外なのでCIでは動かない |
| 受領した全記録の再生 | `tools/replay_trace.py corpus` | 記録した画面と呼び出しを今のコアへ順に渡し、最初に違う所を挙げる。違う操作をした後のゲームの応答は分からない |
| Swiftの結合 | `patches/loopctrl/check_ngg2.py`（全部の場合と49の故障）、保存・受領・掃除・ループの `check_*.py`。走らせる場合の一覧は `mac-cases.json` | 製品のRuntimeとCをつなぎ、画面・触る処理・ゲームは作り物。macOSの[native workflow](../.github/workflows/native.yml)で全部動く |
| 通信と回収（iSHの予備） | `tests/test_native_*results*.py`・`test_continuous_client*.py`・`test_field_session.py` など | 実際の暗号とHTTP、取消、記録の照合。相手は作り物 |
| ビルドと配布物 | `patches/loopctrl/test_*.py`・`check_perception_build.py`・`verify_package.py`・`tools/release.py` | 封印・実際のコンパイルの引数・IPAの中身・来歴。ゲームが入力を受けた証明ではない |
| 実機 | [README](../README.md)の手順 | 実画面で、店へ行って3品を判定できた割合。これだけが成功の主指標 |

Pythonの全試験はpushごとに[CI](../.github/workflows/ci.yml)が走らせ、全部の合格と、試験の一覧が `tests/baseline.json` と同じことを見る。Swiftの検査と実際のビルドは[配布のworkflow](../.github/workflows/release.yml)の試し運転で全部動く。

```sh
python3 tools/regress.py --since main                       # 変えた所に関係する試験
python3 -m unittest discover -s patches/loopctrl -p 'test_*.py'
```

作り物の成功・再生の一致・ACK・HTTPの成功を、実機の成功や速度の達成と呼ばない。録画に無い操作の後の画面を作って実機の再現と呼ばない。調整に使った画像を、未知の画像での評価に使わない。
