# PoseMannequin 改良ラウンド5 side修正・プリセット13種・Undo・JSON設定（2026-12-12）

## 経緯・制約（正直な線引き）
- ユーザー指示 2026-12-12 00:00「さらに改良改善を進めて」。区切り 2026-12-24
- 本ラウンドはサブエージェント実施のため CDP（Gemini/Grok同一チャット）・PCブラウザ・ComfyUI・Qwen（GPU）に直接届かず、三者審議とControlNet実測は未実施。代わりにGLB骨格のFK数式シミュレーション（VMレンダリングなし、骨格数学のみ）で角度を決め、検証可能な範囲を実測した
- FKシミュレータ妥当性：ラウンド4実測値を再現（つま先接地持ち上げ74.7mm、膝立ち膝y0.051m・足首y0.083m、椅子座り膝x±0.129m・足首y0.058m、片腕上げ手首y1.533m）

## 発見（有効打）
- 旧 `side` ポーズ [0,0,90] は横寝でなく直立ヨー回転だった。Root rest -90°X がローカルZをワールドYへ写すため。実測bbox 14.1%x85.0% は直立プロファイルと一致し、横寝のつもりの記録と食い違っていた
- 修正：side = ローカルY [0,90,0]（ワールドZロール）＋rootDy+0.16m＋俯瞰カメラ。骨盤y0.158m・頭y0.158mで体軸水平を確認。旧挙動は side_profile として完全温存（FK数値一致）

## 実装
- プリセット6種追加（計13種）：squatting（骨盤y0.416m・膝z0.323m・足首y0.071m・sole誤差0.2mm）/ one_knee（膝y0.051m・接地足首y0.065m・sole+2.0mm）/ floor_sitting（骨盤y0.127m）/ look_back（両足接地維持、骨盤を回すとsole21mm浮くため体幹のみ捻り、顔fwd x0.975・z-0.065で肩越し）/ side_lying（rootDelta対応、肘・手が床を貫通しない角度をグリッド探索）/ prone_propped（肘y0.066m・手y0.083m・手z1.288m）
- 接地ゲート：骨盤y<0.25m（床座り）では接地スキップ。床座りは踵接触点が床下50.1mmにあり、従来方式だと骨盤が50mm浮いた。膝立ち・しゃがみ骨盤y0.41mとは分離可能
- Undo/Redo：Ctrl+Z/Ctrl+Y＋ボタン、poseDataスナップショット50件、プリセット/ポーズ/リセット/import/スライダー離しでコミット
- ポーズJSON：settings（preset/exportSize/lineWidth/faceMode）を追加同梱（version=1維持、旧ビューアは未知フィールド無視）。import検証強化：ゼロ/非有限クォータニオンはNaN化せずskip報告、モーフ0-1クランプ、カメラ有限値・FOV10-120クランプ、FOVセレクト同期
- 書き出しファイル名：posemannequin-<preset>-<timestamp>-openpose/depth/pose（上書き事故防止）

## 検証（本ラウンドで実施済み）
- node --check 構文OK、build_viewer.py 再生成 4,047,820バイト、外部URL 0件、md5 63d500986e269ae48fa1111e7ed728b1
- プリセット13種すべて関節リミット違反0件（limitFor照合）
- FK回帰：既存7プリセット・standing/supine/prone 数値不変、side_profile＝旧side完全一致

## 未検証（親エージェント／PC側で要実施、採用判定はここまで保留）
1. CDP実ブラウザ回帰：standing Depth非黒114,041px max244、supine俯瞰bbox73.3%x85.0%、JSON往復差4.7e-8、53ボーン
2. 新6プリセット＋side（横寝）俯瞰のControlNet追従（OpenPoseXL2・強度0.9・832x1216・2seed、計14枚目安）＋シート画像
3. 三者審議（Gemini/Grok同一チャット）で本ラウンド判定レビュー。swing-twist/手指21点/Depth正面は不採用継続
- 上記が通れば12/24区切りの最終確認完了。落ちたプリセットは角度調整か不採用へ

## 判定
- side修正・接地ゲート・Undo・JSON設定/検証・ファイル名：採用（FK実測＋構文/ビルド検証済み、回帰なし）
- 新6プリセット：仮採用（骨格数学では成立、ControlNet追従が最終判定）
