# OBD USB Gate

Caristaへの給電を車両USBのオン・オフに連動させる12 V車向けOBD-IIアダプターです。

## 現行構成

**R8基板＋R9ケース**。車両側オスJ1はケース底面に固定し、短い電線で基板の同番号ランドへつなぎます。Carista側メスJ2は右側に基板直付け、USB-Cは左側です。緑LEDはCarista側16番への給電を示します。

| データ | 場所 |
|---|---|
| 編集用KiCadプロジェクト | [pcb/R8](pcb/R8/Carista_L90_R8.kicad_pro) |
| ケースCADと再生成スクリプト | [case/R9](case/R9) |
| ケース組立手順 | [組立メモ](case/R9/README_ja.txt) |
| 基板発注用Gerber・ドリル | [Gerber ZIP](manufacturing/Carista_L90_R8_Gerber.zip) |
| 印刷用STL・開口ゲージ | [manufacturing/R9_STL](manufacturing/R9_STL) |
| 基板原寸図とケースプレビュー | [docs](docs) |

基板は61 × 56 × 1.6 mm、ケースは75 × 90 × 27.6 mmです。購入品の嵌合、底面開口と押さえ部、車両内装との干渉は現物未確認です。はんだ付けや基板発注の前に、原寸図と開口ゲージで確認してください。

## ライセンス

プロジェクトのオリジナル成果物は[MITライセンス](LICENSE)です。設計に使ったKiCad標準ライブラリのライセンスと適用除外は[KiCad Libraries License](https://www.kicad.org/libraries/license/)に記載されています。
