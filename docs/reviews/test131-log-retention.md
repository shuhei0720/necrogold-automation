# TEST131: 検証と独立レビュー

2026-11-30（日本時間）。[計画](../plans/test131-log-retention.md)。実機整理完了・通常開始・速度は未受入。

## 計画レビュー

独立担当retention131_reviewが要件・設計・異常系・運用を照合。P0なし、P1二件を計画へ反映した。旧campaign通常開始で全旧ZIPを再SHAする箇所を新入口のprepared ledgerで回避し、明示回復を維持する。公開済みparentと未回収childが混在するcampaignは全体を保持し、回復用linkを残す。両者の反例を新試験へ割り当てた。

未作成の消費済み予約UUIDを墓標化し、共通retired decoderの直接create/reserve・Runtime拒否と退役ID別resident解除を実装レビューで確認する。現時点は計画確認であり、実装・試験合格を先取りしない。
