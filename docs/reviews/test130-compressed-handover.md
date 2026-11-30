# TEST130: 圧縮引渡しの検証

2026-11-30（日本時間）。[計画](../plans/test130-compressed-handover.md)・[契約](../contracts/storage-handover130.md)。実機DIAG130の結果に基づく通信/圧縮/leaseの限定変更。通常ゲーム・認識・C/R12/Ringは変更しない。実機引渡し完了と速度は未受入。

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
