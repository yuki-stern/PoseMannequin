# PoseMannequin Phase2 実ControlNet追従確認 三者相談・実測（2026-12-11夜）

## 経緯・環境実測
- ユーザー指示 2026-12-11 22:14「やろかー」。区切り 2026-12-24
- PC実測 22:15 load 0.00-0.04、Tctl 36.3℃、ComfyUI queue空。Gositaライブ送出ffmpeg（-c copy）は稼働中だったが負荷低く、生成中もTctl最大47.8℃、終了時34-36℃。85℃停止条件に抵触なし
- ローカルComfyUI ControlNet: OpenPoseXL2.safetensors / controlnet-canny-sdxl-1.0.safetensors。Depth用ControlNetは無し（Depth追従は未実測、モデル導入が前提）
- 生成は全てローカルPC ComfyUI。VMレンダリングなし

## 三者相談（CDP同一チャット、タブ保持）
- Gemini: 逆抽出PCK方式、許容0.25H（約35-40px）で主要14関節中12点以上、左右入替・欠落・逆折れ即NG。顔5点M字は破綻要因になり得る、同一シードA/B（フル/顔なし/鼻のみ/縮小）推奨。強度0.85・end0.80・steps28・CFG5.5。面の裏返りはOpenPose 2D仕様限界でswing-twistでは直らない。線幅短辺1%は標準約4pxより太い指摘
- Grok: standing短辺5%以内、supine 8-10%許容、即NG条件はGeminiと一致。顔5点A/B推奨。強度0.8・end1.0（問題時0.8-0.9）・steps20-30・CFG5-7
- 一致: 姿勢別基準、即NG条件、swing-twistはパラメータ・シードを振っても残る同一箇所の破綻でのみ要否判定
- Muse採用条件: 強度0.9・start0/end1.0・steps25・CFG7・832x1216・Illustrious-XL-v2.0（両者推奨範囲内）

## 実測（書き出しPNGそのまま投入）
- standing（export-openpose.png、骨格bbox幅50.1%・高57.9%）: 生成は腕が斜め下へ開き脚も骨格どおり。四肢欠落なし、左右入替なし、顔破綻なし。追従合格
- supine（export-openposeSupine.png、正面カメラ短縮投影、骨格bbox幅37.9%・高15.5%、画面下部）: 生成は寝姿勢にはなったが全身が画面いっぱいに拡大され、骨格の位置・縮尺には追従せず。プロンプト優位
- supine切り分け: 骨格を切り出して画面中央へ拡大配置（framed）しても結果はほぼ同じ寝姿勢イラストで、骨格形状への追従は限定的。正面短縮投影の骨格は2Dとして解釈が曖昧で、拡大だけでは直らないことを実測
- 画像: cn-test-2026-12-11/sheet.jpg（standing骨格/生成、supine骨格/生成、framed骨格/生成）

## 判定
- standing系（骨格が画面に大きく写る通常ポーズ）: 実ControlNet追従は成立。顔5点M字による破綻も今回出ず
- supine正面短縮投影: そのままでは不成立。原因は捻じれではなく投影・フレーミング（骨格が小さく下部に寄り、奥行きが2Dで潰れる）。対策は書き出し時にカメラを俯瞰へ回して骨格を大きく写す運用、またはビューア側に「被写体フィット（auto-frame）」と寝ポーズ用カメラプリセット追加
- swing-twist化: 今回の破綻は投影起因で、関節の捻じれ破綻は実測されず。着手根拠なし（保留継続、三者一致基準どおり）
- Depth: モデル不在のため未実測。Depth ControlNet導入後に同条件で確認するのが残作業

## 残作業と12/24見通し
- 寝ポーズ用カメラプリセット／auto-frame書き出しの実装と再実測（本命）
- Depth ControlNet導入後のDepth追従確認
- 顔5点A/Bと線幅（1% vs 標準相当）は、破綻が出た場合の切り分け軸として保留
- swing-twistは捻じれ破綻の実測が出た場合のみ
