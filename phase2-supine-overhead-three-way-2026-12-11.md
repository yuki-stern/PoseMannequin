# PoseMannequin Phase2 寝ポーズ追従 三者審議・実測・実装（2026-12-11夜）

## 経緯・環境実測
- ユーザー指示 2026-12-11 22:24「なら出せるまで三者で審議」。区切り 2026-12-24
- 前記録 phase2-controlnet / phase2-export / phase2-offline を原文読み戻し。前回workflow・seed・promptは生成PNGメタデータから回収（seed12346、強度0.9、end1.0、steps25、CFG7、832x1216、Illustrious-XL-v2.0、OpenPoseXL2）
- PC実測: load 0.24、Tctl 35.8℃、ComfyUI queue空、GPU 0%。生成中Tctl最大45.9℃、85℃停止条件に抵触なし。生成は全てローカルPC、VMレンダリングなし。Gositaライブ送出（-c copy）は稼働中だが負荷低く生成と競合なし

## 三者審議（CDP同一チャット、タブ保持）
- Gemini: A俯瞰+auto-frame最優先、B斜め45第2、E横第3、D Depth第4、C正面auto-frame不採用。根拠は骨格面積比（standing 29.0% vs supine正面 5.8%）。合格基準: 逆抽出bbox中心ズレ短辺10%以内・幅高誤差±15%、PCK 0.25Hで12/14、四肢欠落・左右入替ゼロ。Depthは後回し（正面ローアングル必須時のみ。xinsir/controlnet-depth-sdxl-1.0 約2.5GB、併用強度OpenPose0.80/Depth0.45-0.55）。auto-frameは3Dカメラ距離調整で、2Dスケール禁止、線幅は解像度基準固定。プロンプト視点タグ必須（from above等）、2x2切り分け実験を提案
- Grok: 結論行のみ回収「優先はA（真上俯瞰+auto-frame）→E（横カメラ）。Cは2D拡大で直らなかった実績から優先度低。Depthはカメラ変更で不成立確定してから」。本文はUI仮想化でDOMに出ず、再掲依頼2回でも本文が表示されなかった（失敗記録。同一エラー3回で深追い停止、結論行で審議成立と判断）
- Muse採用: A/B/E/Cの4カメラ+プロンプト有無+特徴ポーズ+seed違い+強度1.0を実測比較。判定は目視（DWPose逆抽出はローカルに無く、SDPoseは未検証のため使わず。PCK数値は未測定と明記）

## 実測（seed12346、条件は前回と同一）
骨格bbox（832x1216、18/18点）:
- A俯瞰: 66.1% x 77.0%、中心50.0/49.2
- B斜め45: 57.9% x 56.1%、中心50.0/53.2
- E横: 83.7% x 7.0%
- C正面auto-frame（真のカメラ寄せ）: 90.9% x 48.2%（初回106.8%で手首画面外→距離修正）
- A俯瞰・特徴ポーズ（右腕上げupperarm_r z-110、左膝立てthigh_l x-70+calf_l x55、可動域クランプなし）: 65.3% x 81.0%

生成判定（目視、四肢欠落・左右入替は全案なし）:
- A俯瞰+from above: seed12347・12348は腕斜め下・脚まっすぐまで追従合格。seed12346は構図（頭上・足下・全身・仰向け）追従も腕脚が曲がりアニメprior寄り。強度1.0でも同傾向（seed依存の外れ）
- A俯瞰+視点タグなし: 構図追従、腕脚prior寄り（12346のみ。タグ有無の切り分けはseed交絡のため未確定）
- A俯瞰・特徴ポーズ: 右腕上げ・左膝立てがそのまま出て追従合格
- B斜め45+from above/high angle: 構図追従、腕脚は部分追従（腕が胸前、脚交差）
- E横+from side/profile: 斜め全身に回転され位置・縮尺不追従（縦構図に横骨格は合わない）
- C正面auto-frame: 斜め全身化し不追従。Gemini予測どおり不採用確定（2D拡大でもカメラ寄せでも正面短縮投影は直らない）
- 画像: cn-test2-2026-12-11/sheet1.jpg（5案）、sheet2.jpg（特徴・seed違い・強度1.0）、sheet-final.jpg（判定つき7行）

## 判定
- 寝ポーズ追従は「俯瞰カメラ+auto-frame+from above」で成立（3seed中2seed完全追従、1seed構図のみ、特徴ポーズ追従）。有効打として確定
- Depthモデル導入は不要（後回し）。正面ローアングル短縮投影をどうしても出したい場合のみ有効打になる条件付き
- swing-twistは今回も捻じれ破綻の実測なし、着手根拠なし継続

## 実装
- viewer-template.html: setCameraPreset（overhead/oblique/side/front。体軸=鼻-股中点、肩軸から方向決定。俯瞰upは頭方向、standing等の垂直体軸はフォールバック）とautoFrame（投影bboxを85%へ3Dカメラのドリー+パン4回反復、2Dスケールなし、Depthと同一カメラ）追加。UIボタン5点。寝ポーズ（supine/prone/side）選択で自動俯瞰、standingで正面復帰
- build_viewer.pyで再生成（4,031,201バイト、外部URL 0件、node --check OK）、PCへ配置しmd5一致確認

## 検証（CDP作業用プロファイル実ブラウザ、タブ閉鎖済み）
- standing回帰: Depth非黒114,041px・max244で従来と完全一致、OpenPose 18/18
- supine選択→自動俯瞰: 骨格bbox 73.3% x 85.0%、中心50.0/50.0、Depth非黒244,612px・max247
- oblique: bbox 85.0% x 82.0%
- JSON往復差 4.7e-8、53ボーン
- UI書き出し骨格（bbox高85%）で生成seed12347も追従確認

## 残作業と12/24見通し
- 顔5点A/B、線幅は破綻が出た場合の切り分け軸として保留
- Depth追従はモデル導入時のみ（現時点で不要と判定）
- swing-twistは捻じれ破綻の実測が出た場合のみ
- 区切り12/24までの残りは上記保留項目のみで、必須実証は完了

## 三者コードレビュー（実装後）
- Grok: 問題なし。次手は顔5点A/B→追加ポーズ検証、Depth・swing-twist不要
- Gemini: 陥穽3点指摘。(1)俯瞰up書き換えとOrbitControls競合（controlsがupを構築時に捕捉しドラッグ破綻）→ up変更時にcontrols再生成（resetControls）で修正。(2)standingでoblique/sideのゼロ除算NaN懸念→本実装は外積でなく水平成分+フォールバックのため該当なし、全4ポーズx4プリセット=16組合でNaNなし・18/18点実測。(3)autoFrameパン符号は中心50/50で正、nearクリップは最小距離0.4mガード追加。次手優先: 顔5点A/B→カメラ修正（済）→プリセット拡充、Depth・swing-twist保留
- 修正後検証: 俯瞰プリセット後のポインタドラッグでカメラ正常移動（NaNなし）、supine俯瞰bbox 73.3%x85.0%維持、prone俯瞰67.5%x85.0%。sideポーズは自動カメラをsideへ変更（横向き体軸は俯瞰で薄くなるため。side/side bbox 14.1%x85.0%）
- 最終viewer: 4,031,815バイト、md5 4fb36840d1ae49e8ad76f055cd8ce087、PC配置済み
