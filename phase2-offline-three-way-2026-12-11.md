# PoseMannequin Phase2 CDN依存解消（オフライン単体化）三者相談・実装（2026-12-11夕）

## 経緯・実測
- ユーザー指示 2026-12-11 17:27「進めてくれたほうがええな、一応、のこり13日もないし」。区切り 2026-12-24
- PC再実測 17:27 load1.32・Tctl41.3℃、Qwen GGUFダウンロード中（curl稼働）、ComfyUI idle常駐8188。重いGPU生成と重ねないため軽作業のCDN依存解消を本命とし、実ControlNetはダウンロード完了後の次回へ
- 前区切り記録 phase2-export-three-way-2026-12-11.md を原文読み戻し

## 三者相談（CDP同一チャット）
- Gemini：「PoseMannequin コードレビュー報告書」チャット。(a) importmap＋data:text/javascript;base64 URI が file:// で最も確実・低リスク。モジュール間 import 'three' をブラウザ標準ローダが解決し書き換え不要、base64化で </script> 問題も回避。(b) Blobは結局importmap併用で工程増、(c) 連結は名前衝突・正規表現除去の誤爆リスク。MIT全文をHTML冒頭コメントに保持で十分。検証は外部通信0件＋53ボーン・JSON・PNGがインライン化前と完全一致。順序（今回CDN→次回実ControlNet→swing-twistは破綻時）に全面賛成
- Grok：「コードレビュー依頼とMuse要旨確認」チャット。(c) 3モジュール連結・単一module script化が最も確実、(a) data URIは長さ制限・クォート処理で失敗しやすく file:// で不安定、と反対意見。ライセンスはHTML内コメントで十分、検証基準と順序はGeminiと一致
- Muse採用：(a)。対象Chromeで実測して通れば連結の衝突・除去リスクを避けられるため。実測で判明した追加事実：GLTFLoaderは BufferGeometryUtils も import する（推移的依存4つ目）。相対import '../utils/BufferGeometryUtils.js' は data: URI基底から解決できないため、ビルド時に裸指定子 'three/addons/utils/BufferGeometryUtils.js' へ1箇所だけ書き換え（置換件数==1をassert）、importmapで対応付け。vendor実ファイルは無改変保持

## 実装
- vendor/three-0.160.0/ に three@0.160.0 実ファイル4点（three.module.js 1,272,972B / GLTFLoader.js 108,522B / OrbitControls.js 29,868B / BufferGeometryUtils.js 31,906B）＋LICENSEを固定保存
- viewer-template.html（正本）：importmapを data: URI プレースホルダ化、冒頭コメントにThree.js MITライセンス全文（原文にURLなし）
- build_viewer.py 新規：vendor 5点のsha256ピン留め検証、GLTFLoader相対import書き換え（件数assert）、GLB（mpfb/pm-female-shapekeys.glb、現行viewer埋め込みと一致確認済み）埋め込み、外部URL残存チェック付きで posemannequin-viewer.html 再生成（4,027,172バイト、従来2.1MBから増加はbase64化分）
- 生成HTML内 http:// / https:// ともに0件（grep実測）。node --check 構文OK（viewerモジュール＋vendor4点）

## 検証（CDP作業用プロファイル実ブラウザ、file:// Windowsパス、Network offline emulationで遮断、タブ閉鎖済み）
- 読込1.5秒、53ボーン、standing表示、コンソールエラー0、performance resource 0件
- Depth 832x1216：非黒114,041px・max244・背景隅(0,0,0)。OpenPose：非黒20,618px・18/18点。いずれもインライン化前と完全一致
- JSON往復：quaternion最大差 4.7e-8
- 目視 offline-test-2026-12-11.png：standing表示・UIとも破綻なし
- 失敗記録：Grok送信で隠しtextarea（ミラー）へ入れてしまい、レビュー文が1行目だけ届いた。実エディタはProseMirror contenteditableと判明し、単一行化して送り直して解決。Gemini/Grokとも本文仮想化でポーリング安定判定が効かず、読み取り専用スクリプトで返信回収（同一エラー3回以内で経路切替）

## 三者コードレビュー
- Gemini：問題なし。補足2点（置換件数assertは実装済み、ライセンス原文保持はURLなし原文のためそのまま保持できている）
- Grok：問題なし。(a)が対象Chrome file:// で実測で通ったため採用判断は妥当、BufferGeometryUtils対応も妥当、次回順序も問題なし

## GitHub
- README（Phase 2 offline追記＋offline-test-2026-12-11.png埋め込み）、viewer-template.html、posemannequin-viewer.html、build_viewer.py、vendor/three-0.160.0/ 一式、スクショ、本記録をpush。Public維持
- https://github.com/yuki-stern/PoseMannequin

## 残作業と12/24見通し
- 実ControlNet追従確認（書き出しPNGをComfyUI ControlNetへ投入、GPU単独占有時・Qwenダウンロード完了後）。区切りまでの最重要実証
- 肩・股関節swing-twist化＋つま先立ち足裏オフセット個別化は、実ControlNetで捻じれ破綻が実測できたら着手（三者一致）
- 見通し：残りは実ControlNet1件が本命で、12/24区切りまでに十分届く。swing-twistは破綻が出た場合のみ追加
