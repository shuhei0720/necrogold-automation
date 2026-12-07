# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

AIの初期入口は約177KBから16KiB以内へ整理し、旧文書を完全保存しました。実記録評価器は実機の失敗と模擬試験の成功を区別します。Macの実ゲーム本体は未導入・未実施です。

## TEST132: 起動確認と失敗理由の表示（TEST126 build5010）

CI・配布物の確認結果: host11・実Python3.9の52・native148成功 / 原CI IPA・CODE全1373file・native37・実compiler/profile3・全9Mach-O照合済み / 固定Releaseへ配布し、公開後の照合を最新statusへ記録。配布先は以下の固定Releaseです。

起動時の記録確認を、照合済みpublication ACKと小さなmetadataだけで行うようにしました。過去RAW/PNGの全再読とquota復元を通常起動から外します。また、保存確認の失敗が先行guardに隠れて5分待つ経路を直し、失敗時は具体的な条件を表示して停止します。[計画](docs/plans/test132-startup-disposition.md)・[検証](docs/reviews/test132-startup-disposition.md)。

今回campaign・未回収・判定不能の記録、iSHの既存ZIPと途中の控えを保持し、保存・照合済みの過去内部ログだけを整理する方針を維持します。実機で残っているaccepted128件の停止条件は未特定で、この版で解消済みとは扱いません。約5GBの追加コピーは通常開始の条件にしません。

[新IPA](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5010/LoopCtrl.ipa)と[完全source](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5010/source.zip)を両方更新してください。[SHA表](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5010/SHA256SUMS.txt)も同じ固定Releaseです。IPAをSideStoreで上書きした後、LoopCtrlを完全終了→開き直してStart Server、いつものVPNを使います。pairing、既存runtime、保存済みZIPと控えは削除しません。

ゲームをケイデンス・通常オールゾーン1-1でポーズし、いつもの向き・画面端0から、iSHで次の一つのコマンドを実行します。固定Releaseからsource.zipとSHA表を直接取得し、archiveのSHA一致を確認して、新しい `~/necro-test132-build5010/` へ展開・開始します。フォルダ選択は不要です。同名フォルダがすでにある場合は変更せず停止します。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5010/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build5010/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test132-build5010'
    dst.mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(dst)
    scripts = list(dst.glob('*/test_126_retained.sh'))
    if len(scripts) != 1:
        raise ValueError()
    os.chdir(scripts[0].parent)
    fd = os.open('/dev/tty', os.O_RDONLY)
    os.dup2(fd, 0)
    os.close(fd)
except Exception:
    raise SystemExit('取得内容または保存先を確認できません。既存の記録を変更せず、ゲームは開始していません。') from None
print('取得完了。今回と未回収の記録を保護して開始します。', flush=True)
os.execvp('sh', ['sh', 'test_126_retained.sh', '--until-target'])
PY
```

次回は再ダウンロードせず、次で同じsourceを起動します。

```sh
cd "$HOME"/necro-test132-build5010/necrogold-automation-* && sh test_126_retained.sh --until-target
```

未回収の記録があれば回収だけで停止します。その完了表示を確認した後に、上の次回コマンドで通常試験を開始してください。通常1-1ポーズから「初回RS→金壁・通路候補→商店→全商品確認→RS・次回」を確認し、終了後は表示された返却用ZIPと今回の `runtime/test-126-*.zip` をすべて返してください。開始前に失敗した場合は、表示された具体的な理由を返してください。今回の記録保持と次の開始時の過去分整理、商品到達・速度は実機で確認します。

CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b` / CI `47782037416/#10`、build5010。正式結果は host11・実Python3.9の52・native148成功、実IPA・native37/profile3/全9Mach-Oと完全sourceの照合は 原CI IPA・CODE全1373file・native37・実compiler/profile3・全9Mach-O照合済み。SOURCE `CODEの文書4件のみの直接子` とし、source自身と公開後の照合結果は最新statusへ記録します。固定Release・匿名全取得は 固定Releaseへ配布し、公開後の照合を最新statusへ記録。旧APIはf61のbytesへ復元し、明示回復・export・削除前検証を維持しました。未配布CI9の回帰と修正は[検証記録](docs/reviews/test132-startup-disposition.md)に分けて記録します。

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
