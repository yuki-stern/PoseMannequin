# PoseMannequin Phase2 IK最小版 三者相談・実装（2026-12-11未明）

## 経緯・実測
- ユーザー選択 2026-12-11 00:42「マネキンIKを三者で進めて」
- PC実測 00:42 load 0.11、Tctl 34.3℃。00:46 load 0.07、34.3℃。重いGPU生成は重ねていない
- 前区切り記録 phase2-fk-three-way-2026-12-10.md を原文読み戻し。GLB実測（ボーン子オフセット）: 腕 l1=0.2175m / l2=0.1979m、脚 l1=0.3487m / l2=0.3578m。ボーン長手はローカルY方向

## 三者一致（Gemini・Grokとも analytic two-bone）
1. アルゴリズム：analytic two-bone IK。肘・膝は実質2関節で余弦定理により一意に決まり、CCD/FABRIKより決定的でコードが短い。GeminiはThree.js標準CCDIKSolverが重くFK共存が煩雑と指摘
2. チェーン：arm=(upperarm, lowerarm, hand)、leg=(thigh, calf, foot) の4本。clavicle/ballはIKに含めずFK分離（鎖骨を混ぜると3ボーン化し解析解が崩れる：Gemini）
3. pole：hintベクトル＋swivel角1スライダーが最小（Gemini）。Grokも任意ベクトル＋未指定時は現曲げ方向維持
4. FK併用：IK解決後にローカルquaternionを書き戻し、delta逆算でFKスライダー同期
5. JSON：ローカルquaternionのみ保存、IKターゲットは保存しない（ロード時は現在位置から再配置）。既存形式と完全互換
6. 順序：IK単体を先に通し、可動域クランプ→接地拘束は次区切り。制限をIK途中に入れると解析解が壊れる（Gemini）
7. 落とし穴：world/local変換とupdateMatrixWorld、rest回転を前提にしない方向差分回転、到達不能は d=(l1+l2)*0.999 クランプ＋acos引数制限、特異点はpole方向フォールバック

## Museレビュー・採用判断
- 両者一致のため analytic two-bone を採用。回転適用は「中間関節の目標位置を余弦定理で決め、world空間で setFromUnitVectors(fromDir,toDir) を求め、localQ = parentWorldQ^-1 * (q * worldQ)」方式。rest軸の仮定に依存しない点が根拠
- pole初期値：肘=後方(-Z)、膝=前方(+Z)。キャラクター正面が+Z前提の仮説で、目視で肘・膝の向きが自然だったため現時点では成立。寝ポーズ時はswivelで調整する運用
- Grok「IK中はFKスライダー無効化」は不採用。同期表示のみで混乱は小さく、無効化は操作感を損なうため（仮説、目視で問題あれば再検討）

## 実装（コードは三者レビュー対象、レビュー依頼送信済み）
- viewer-template.html にIK追加、posemannequin-viewer.html 再生成（2,087,604バイト）
  - チェーン選択（arm_l/arm_r/leg_l/leg_r）、ターゲットXYZスライダー、swivel角スライダー
  - オレンジ球ターゲットのドラッグ操作（カメラ正対平面、ドラッグ中はOrbitControls無効）
  - sync target to current ボタン、ステータスに到達誤差mm表示＋クランプ表示
  - solveIk / IK_CHAINS を window.__pm に公開（自動テスト用）
- コード差分要約：IK_CHAINS定義、solveIk（余弦定理＋pole直交化＋swivel）、rotateBoneWorld（world→local変換）、buildIkUi（スライダー＋球ドラッグ）。既存FK/JSONコードは変更なし

## 検証（CDP作業用プロファイル実ブラウザ、タブは閉じた。Gemini/Grokタブ残置）
- 53ボーン読込、ターゲット球表示、FKスライダー同期（upperarm_l 53°/21°/59°表示）を目視確認。スクショ ik-test-shot.jpg
- 到達可能ターゲット：arm_l / leg_l / leg_r とも到達誤差 0mm
- 到達不能ターゲット：クランプされ最接近姿勢で停止、NaNなし（arm_l遠方指定で誤差132.5mm＝届かない分、仕様どおり）
- JSON往復：53ボーン、quaternion差最大 4.7e-8（正規化の浮動小数誤差、実質ゼロ）
- node --check 構文OK
- 失敗記録：初回テストはWSLの /tmp パスをWindows Chromeで開こうとして読み込めず停止。原因はファイルシステム境界（Windows側に /tmp が無い）。Downloadsへコピーして解決。再試行は原因対策後1回で成功

## 三者コードレビュー結果
- Grok：問題なし。pole固定方向もswivel補正で最小実装として十分
- Gemini：基本問題なし＋改善2点。①pole hintをワールド固定から体幹（spine_03/pelvis）基準へ（寝ポーズで肘・膝フリップ防止）→ 採用・実装済み（restWorldQ差分でhintを回転、再測定で誤差0mm維持）。②下限クランプ追加 → 実装済みだった（d下限 |l1-l2|+1e-4、acos自体不使用のためNaN経路なし）

## 残作業
- 可動域制限（IK出力後クランプ）、接地拘束（足裏Y>=0）
- デモGIF/スクショ、X証明投稿、Grok for Builders申請フォーム実画面確認
- Three.js CDN依存の解消（Phase4）
- 区切り 2026-12-24
