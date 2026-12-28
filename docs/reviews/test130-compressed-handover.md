# TEST130: 圧縮引渡しの検証

2026-11-30（日本時間）。[計画](../plans/test130-compressed-handover.md)・[契約](https://github.com/shuhei0720/necrogold-automation/blob/test178-build5063/docs/contracts/storage-handover130.md)。実機DIAG130の結果に基づく通信/圧縮/leaseの限定変更。通常ゲーム・認識・C/R12/Ringは変更しない。実機引渡し完了と速度は未受入。

## 実機からの根拠

19:06画面はDIAG130 complete、native_i386、64KiBの中央値301.786ms、RAWの先頭巻圧縮率17.1％、fresh原本確認46秒。RPC・認証/復号・JSONの反復と200秒の全確認を減らす。RAW全5GiBの比率や所要時間を試料から保証しない。元画像hash・端末識別子・pairing値・raw ZIPは公開せず、転記をGit外へ保存した。会話画像のfile hashは取得できていない。

新actionは最大1MiBを一回圧縮し、256KiB以内に収まり小さくなる場合だけraw-DEFLATE、それ以外は256KiB identityで返す。対象FDの全SHA・前後witness・named inodeを毎回確認する。新wireだけ1MiB、旧512KiBと小query2秒は維持。hostは64KiB以下でinflateし、厳密なEOF・余剰/連結stream・長さ・ID/SHA・MACを検証する。nativeの前進後残期限を送信開始時刻に結合し、8秒RPC＋1秒余裕が不足する時だけ再確認する。

新しい未確定巻はlevel1で保存し、既存の確定巻はbytesを変更せず再利用する。通常のZIP形式、全巻の最終照合回数、SHA/CRC/mode/fsync、削除前fresh原本検証と実worker drain、UNKNOWN同proof status-onlyを保持する。新転送のcap130判定は旧128の耐久intent解決後に置く。

## 意味Redと環境失敗の区別

clientは旧validator/request経路で圧縮schema/新actionが拒否される意味assertion Redを実Python3.9で取得後に実装。新cap metadataも16 assertionの意味RedからGreenへ進めた。空fileの直接API例外も意味Red→Greenで追加した。旧test/assertは変更しない。

最初のMac run46398508837/#1は、新しいSwift fixtureの配列をtupleと記したcompile失敗だった。製品のRedとして数えず、fixtureの型付き配列だけを直した。run46398990884/#2 / CODE2a1d9ee09e39781c9fa9c74c97c006800774eb8cでは公開済み3010 CODE7fe3963を別checkoutへ適用し、実Swift/Clangでコンパイルして、正しい公開原本/catalog/SHAを用いたpublic queryが-32602となる `FAIL runtime_handover130_compressed_read_admitted` だけを確認した。

この意味Redの元artifact15369731602（8,238B、SHA `112c572976b5702d1a365f63edb09af022e42bee23c32de9cb4f86d1e3215e93`）を全取得・CRC・receipt qualified/単一failure・基準native3SHAとfixture `972d551d094acd19887a5b919ed79e9af4f87d982be30f4077cd7a1c9e7765c5` へ照合後にnative製品実装を開始した。

## 限定検証と未実施

| 範囲 | 保存前の結果 | 次の確認 |
| --- | --- | --- |
| 新client codec/request/lease/lifecycle | 新20件はhost・実CPython3.9.25で合格 | 最終CODEのCIで同一入力を確認 |
| 旧helper55＋managed9＋新20＋診断15 | 実CPython3.9.25の99件をpreflightで合格 | 公式CI99件・完全source binding |
| cap130 metadata＋旧128 metadata | 新6・旧6が合格、旧128fixtureは不変 | 新host11とactual package |
| source/CI guard | 5件、実git archiveのDOS100644/Unix100755と異常4種を合格 | 最終CODE全blob/mode照合 |
| native新範囲 | Spool6 / public Runtime1 / 新action排他3を用意 | 実Macで全件実行、Python raw-inflate相互運用 |
| native旧関連 | 旧Spool73 / Runtime17＋bridgeのassertを保持 | 実Macで変更後に関連再実行 |
| IPAと完全source | G1/G2 seal・native37の3変更/34保持を私的stageで確認 | 実iOS build・profile3・全9MachO・固定公開 |

client試験の一時的な並列実行は同じHOMEのdevice_lockで競合したため、その失敗logを残し、直列で合格を確認した。排他やassertを弱めていない。rootがCODE ZIP mode gateを確認した際、Gitの100644はcreate_system0/external_attr0でmodeを省略する実形式だと分かった。旧gateの実archiveに対する意味Redを記録し、Git100644のこの形か、厳密なUnix modeだけを認める二分類へ直した。実行可能100755をDOS扱いで通さず、mode検査自体を省略しない。

独立担当の設計・最終製品差分レビューはP0/P1なし。空fileのP2は契約・validator・fixtureを同じstrict identity-empty例外へ揃えて解消した。新compressed actionのstream busy・実legacy body/tail/dispatch return・短期read排他中のstart/次read拒否とdefer解放を追加し、旧128の固定scopeやcheckerを緩めない。

未公開candidateの全source identity＋host11も、固定upstreamへ適用したsealに対して合格した。最終CODEのCI成功を先取りするものではない。workflowのpush filterはsource binderと同じ19個の非文書pathを明示・sortし、wildcardで範囲を広げない。

通常ゲーム179件・startup14・storage admission8・public preview1・legacy ObjC4等は今回の変更対象外で、新たな成功件数へ加算しない。native34保持とC/R12原本40/Ring15・binary・初回RS入口の全bytes不変で変更範囲を確認する。iPhone memory peak・速度・全原本引渡し・重複整理後の通常周回は実機で別に確認する。

## 公式CIと実IPAの五項目照合

CODE `241de5ea635e9af2bc49d5960f6ea4e94ebe05cd` / CI46401080664/#3 / app4003は成功。host11、実CPython3.9.25の99、新Spool6/public Runtime1/排他3と旧Spool73/Runtime17＋bridgeを全て実行・合格した。実iOSビルドも成功し、未署名IPA18,805,056B/SHA `f700723f53ca8951b7509f5e682e3254fd26ec3db85c6ea8c7545113fa5aae30` を作成した。

独立レビュー済みread-only readerをroot GOと実入力8件のSHAへ結合し、元3artifactを全取得した。package15371272811/30,501,999B/SHA75cabeba、validation15370753226/3,103,091B/SHAdb3860d6、host15369074967/44,369B/SHA3666dd56。CI同一性、完全1352 Git blobとmode（DOS100644 1316＋Unix100755 36）、sealed native37の3変更34保持、宣言由来試験、実compiler/profile3、全9実MachOを全てPASSとした。新130 HOST inventoryは206sources/767tokensで旧私的listを流用していない。

verification SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`、scope SHA `bc19c884a8c69e2ea4854f29e85cfb72ae243efd1edb97e476d5d9eb361d59bd`、inventory SHA `c009b20c2cadb70dcf50eacd49393558bb86bf113234fbd1dfe4e4e018a4750a`、reader SHA `0a9a28e1d15ad171610dc22bbdb77f9758b821246904e4447c1f9c078084abe1`。reader自体はcompiler/product試験・network・IPA実行を行っていない。実Mac試験のUIKit/XCTest/daemonはfake境界を含み、実機受入とは区別する。

次にCODEの直接子へ既存Markdown5件だけを反映し、Git全blob/modeと公式完全SOURCE ZIPのbytes/CRCを照合してから固定Releaseへ保存する。IPAの再ビルド・旧tag/assetの置換は行わない。SOURCEに含めた最新状態は詳細へのリンクを残して短縮し、AGENTS＋status＋contextの初期読込を16KiB以内へ戻す。過去の詳細・元statusは各検証記録・修正表・Git履歴に保存される。実機の速度・全引渡し・通常周回は未確認。

## 固定公開の全取得確認

SOURCE `49c0e5399590858f6afd81190f2087352283f786` はCODEの直接子で既存Markdown5件だけを変更した。公式ZIP11,332,123B/SHA `636d16d790f272a5c61e5dbece5b4f13b47b8449853f91582c731a39ff024f05` の全1352 Git blob/mode・CRC・同nativeを照合（SOURCE proof SHA `026472c08df14f9b2a10b8acd4153855f86d3c1e4edb22acfdcd7c7d2607969c`）。

新publisher branchのcommit875fcdb742025f316bd3e80a9b5c46f73258b3a8 / run46405076945は配布だけの1job成功。元の検証済みartifact15371272811を再ビルドせず、空draftからrelease463244997/tag test126-build4003へ固定3assetを保存・公開した。旧tag/assetは変更していない。3assetを匿名全GET200し、元IPA18,805,056B/SHAf700723fと公式SOURCEの全bytes、GitHub digest/size、両ZIP CRC、軽量tag→SOURCEを確認した。SHA表156B/SHAcdf5cef4。

public proof SHA `543331709db91d765df4ee6eb8d9292c7bccb014b9075a82c7edd563732935ea`。私的公開照合の初回はSHA表の期待文字列に改行escapeを誤記したため停止した。公開GET自体は全て完了・SHA一致で、期待文字列の生成だけ直し同じ取得物の元bytes一致と表全体を確認した。公開assetを変更せず、製品試験Redにも数えていない。

公開済みSOURCEを実際に全取得・SHA確認・展開するiSH入口を確認し、tty復帰とmanaged shell引数を検証してから返した。preflightではtty/execを捕捉し、実機RPCやゲームを実行していない。更新後の速度・引渡し・通常周回は利用者の実機で確認する。
