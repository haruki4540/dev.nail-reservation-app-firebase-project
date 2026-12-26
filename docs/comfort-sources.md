# 画面酔いの文献集(別セッションへの引き継ぎ用)

2026年12月26日に調べた。この文書だけで使えるように、結果、条件、限界、使い方を書いた。レプロボに決めた値と実装は `docs/comfort.md`。

## 先に読むこと
- 目的は、スマホの3Dロボットアクションで画面酔いを減らすこと。**スマホのゲームで直接調べた論文は、1本も本文を読めていない**(一番近いものは「読めなかった資料」のS1)
- 論文の多くはVRゴーグルの実験。向きの参考にはなるが、数値をそのままスマホの上限値にしない
- 確かさの印
  - **◎** 普通の画面での実験
  - **○** VRの実験で、統計の差が出た
  - **△** 差がはっきりしない、結果が食い違う、または間接的な話
- 読んだ範囲: 「結果」は結果の数値まで確認した。「要旨」は要旨と一部だけ。引用や数値を使う前に、元の論文を開いて確かめる

## 結論
| 設計で決めたいこと | 文献から言えること | 確かさ | 資料 |
|---|---|---|---|
| 細かい揺れ | 毎秒1回の揺れは、0.2回より不快 | ◎ | P1 |
| 画面との距離 | 50cmより100cmの方が不快が少ない | ◎ | P1 |
| 見下ろしながらの回転 | 見下ろす角度が45度の時に最も不快。0度と90度は低い | ◎ | P1 |
| 動かない目印 | 現実の水平に固定した線で酔いが減る。映像と一緒に動く線と十字の印では減らない | ○ | P2 |
| 回転の軸 | 縦、横、傾きのどれでも酔いが増える。どれが一番悪いかは決まっていない | ○ | P3、P4 |
| 移動の速さ | 毎秒3mから10mまで悪化し、それより速くても横ばい | ○ | P5 |
| 照準 | 自分で操作する時は、中央の照準で酔いが減った | ○ | P6 |
| 画面の端を隠す | 効いた研究と、差がない研究がある。主な対策にしない | △ | P7〜P10 |
| 遊ぶ時間 | 長いほど悪化する。5分を過ぎると増え始める | ○ | P3、P5 |
| 個人差 | 同じ映像でも差が大きい。強さを選べる設定が必要 | ◎ | P1、P11 |

## 論文
### P1 TVゲームによって引き起こされる3D酔いの評価 ◎(結果)
- 太田、河合、海老根、山口(早稲田大学、セガ)、日本バーチャルリアリティ学会論文誌 9巻4号、2004 [PDF](https://www.jstage.jst.go.jp/article/tvrsj/9/4/9_KJ00007553995/_pdf)
- 条件: 16型の画面、8人、距離50cmと100cm。揺れと回転の映像を見る
- 結果
  - 揺れの映像では、距離100cmの方が不快が少ない(F(1,126)=6.91、p<.05)
  - 不快さは「眼が動いている感覚」と強く関係した(r=0.94と0.89)。「体が動いている感覚」とは関係が見られない
  - カメラの角度45度での回転が最も不快(100cmで p<.05、50cmでは有意傾向)
  - 見る物を置いても、点数の差は確認できない。眼の動きを抑える効果は、酔いにくい人で目立った
- 限界: 8人と少ない。短い映像を見るだけで、操作はしていない

### P2 Visually Induced Motion Sickness on the Horizon ○(結果)
- Hemmerich、Keshavarz、Hecht、Frontiers in Virtual Reality、2020 [本文](https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2020.582095/full)
- 条件: VR、22人。固定した水平線、動く水平線、十字の印、なしを比べた
- 結果: 固定した水平線だけが、ほかの3つより酔いが少ない(なしとの差 p=.016、動く線との差 p=.034、十字との差 p=.015)。条件全体の差は p=.043 で、大きくない
- 使い方: 線は画面の飾りではなく、現実の水平の代わり。スマホでは端末が傾くと、線も現実の水平からずれる

### P3 Cybersickness in the presence of scene rotational movements along different axes ○(結果)
- Lo、So、Applied Ergonomics 32巻、2001 [PDF](https://www.ieda.ust.hk/dfaculty/so/pdf/Lo+So-2001-AE.pdf)
- 条件: VR、男性16人、20分。縦、横、傾きの揺れと、揺れなし
- 結果: 揺れがあると吐き気が増える(p<.001)。軸による差は確認できない。揺れなしでも20分後には少し増えた

### P4 The Onset Threshold of Cybersickness in Constant and Accelerating Optical Flow △(結果)
- Kim、Park、Applied Sciences 10巻21号 7808、2020 [本文](https://www.mdpi.com/2076-3417/10/21/7808)
- 条件: VR、16人、粒が流れる映像。酔い始める速さを測った
- 結果: 縦の回転は毎秒14.61度、横の回転は17.88度(p=.098 で、差は確実ではない)。上下移動は左右移動より低い速さで始まる(差あり)。始まる速さと、酔い全体の重さに関係は見られない
- 注意: **毎秒15度を「安全な上限」として使わない**。この実験の中での平均値

### P5 Effects of Navigation Speed on Motion Sickness ○(結果)
- So、Lo、Ho、Human Factors 43巻3号、2001 [PDF](https://www.ieda.ust.hk/dfaculty/so/pdf/So-et-al-2001a-HumanFactors.pdf)
- 条件: VR、男性96人、30分、毎秒3〜59mの8段階。10人が途中でやめた
- 結果: 吐き気と「自分が動く感覚」は毎秒10mまで増え、その先は横ばい。5分を過ぎると増え始める
- 使い方: 飛行の速度をさらに下げるより、回転を減らす方を先に試す(推測)

### P6 Using Visual Guides to Reduce Virtual Reality Sickness in First-Person Shooter Games ○(結果)
- Seokほか、JMIR Serious Games 9巻3号、2021 [本文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8323020/)
- 条件: VRの宇宙の射撃ゲーム、20代の32人。照準の有無、大きさ、位置を比べた
- 結果: **自分で操作する時だけ**、照準で吐き気と合計点が減った。映像を見るだけの時は差がない。大きさは画面比の30%で、頭の向きに合わせた時が低い
- P2との違い: P2の十字は効かなかった。操作の有無、大きさ、映像が違うので、矛盾とは言い切れない

### P7 Don't Block the Ground(下側を残す視野制限)△(結果)
- Wu、Bailey、Stoffregen、Suma Rosenberg、ACM SUI、2021 [PDF](https://par.nsf.gov/servlets/purl/10343217)
- 条件: VR、41人(男性38人)、各自の機器
- 結果: 地面を残して端を隠すと、制限なしより不快が少ない(平均点で p=.04)。一方、酔いの質問票では差がない(p=.41)。端を隠すと没入感と見やすさは下がった

### P8 Dynamic Field of View Reduction △(結果)
- Zielaskoほか [PDF](https://arxiv.org/pdf/2403.07992)
- 条件: VRでデータを調べる作業、33人が参加し、3人が吐き気で中止
- 結果: 端を隠しても、酔いにも没入感にも差が確認できない。中止した3人は、全員が端を隠さない側だった

### P9 The Effect of a Foveated Field-of-view Restrictor △(結果)
- Adhanomほか [PDF](https://par.nsf.gov/servlets/purl/10193017)
- 条件: VR、22人。隠す範囲の中心を、視線に合わせる方法と固定する方法で比べた
- 結果: 酔いに差はない。視線に合わせると、広い範囲を見ていた。**隠さない条件がないので、端を隠す効果そのものは分からない**

### P10 Evaluating Performance and Gameplay of VR Sickness Techniques in a FPS △(結果)
- Monteiroほか [PDF](https://arxiv.org/pdf/2107.08432)
- 条件: VRの射撃ゲーム、18人。瞬間移動、一部を平面で見せる方法、通常を比べた
- 結果: 酔いの合計点は、組ごとに比べると差がない。瞬間移動は得点が大きく下がった。酔い対策がゲームの成績を変える例

### P11 Vection is the main contributor to motion sickness induced by visual yaw rotation ○(要旨)
- Nooijほか、PLoS ONE、2017 [本文](https://pmc.ncbi.nlm.nih.gov/articles/PMC5381945/)
- 条件: 視界を覆う大きな曲面の画面、毎秒60度の横回転、4回。解析した27人のうち、12人が少なくとも1回酔ったと答えた
- 結果: 「自分が動いている感覚」が強いほど酔いが強い。眼や頭の動きとの関係は確認できない。個人差が大きい
- P1とは逆の結論。画面の大きさと映像が違い、原因の説はまだ1つに決まっていない

### P12 VRCockpit ○(結果)
- Chenほか [PDF](https://arxiv.org/pdf/2205.07041)
- 条件: VRのレース(18人)と射撃(10人)。周りの景色を写す平らな小窓を4つ置いた
- 結果: 吐き気は両方で減った(p=.035、p=.028)。合計点はレースで差がなく(p=.097)、射撃で減った(p=.046)。没入感に差はない

### P13〜P16 補助の資料(要旨)
| | 資料 | 条件 | 結果 |
|---|---|---|---|
| P13 | [Dizmen、So 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10521291/) | 小さな2つの動く模様、13〜16人 | 幅1度、高さ5度の模様2つでも、88%が自分が動く錯覚を感じた。酔いの実験ではない |
| P14 | [Hughesほか 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11618617/) | VRの運転映像、60秒、実験ごとに52人と36人 | 速い映像(時速約190km)は、遅い映像(約97km)より酔う。P5の「横ばい」と合わない部分がある |
| P15 | [Palmisanoほか 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9761034/) | VR、頭を動かす、22人を募集 | 表示の遅れが大きく、ばらつくほど酔う。頭の動きの話で、スマホには間接的 |
| P16 | [傾く部屋での比較 2023](https://doi.org/10.3390/vibration6010004) | 体を実際に揺らす、男性15人 | VRの360度映像の方が、モニターで文章を読むより酔わない。乗り物の中で遊ぶ場合の参考 |

[宮下研究室「VRレースゲームでの動的なトンネリング」2021](https://www.miyashita.com/researches/27JcEPGG28nqnFnWhKdHmK/assets/VR%E3%83%AC%E3%83%BC%E3%82%B9%E3%82%B2%E3%83%BC%E3%83%A0%E3%81%A7%E3%81%AE%E5%8B%95%E7%9A%84%E3%81%AA%E3%83%88%E3%83%B3%E3%83%8D%E3%83%AA%E3%83%B3%E3%82%B0%E3%81%AB%E3%82%88%E3%82%8B%E9%80%9F%E5%BA%A6%E6%84%9F%E3%81%A8%E9%85%94%E3%81%84%E3%81%AE%E8%AA%BF%E6%9F%BB.pdf)は、PDFの日本語が表示できず、結果を確かめられていない。

## 公式の指針
| | 資料 | 内容 |
|---|---|---|
| G1 | [Xbox アクセシビリティ指針 117](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/117) | 揺れ、ぼかし、自動のカメラを切れるようにする。感度、画角、距離を選べるようにする |
| G2 | [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/avoid-or-provide-option-to-disable-any-difference-between-controller-movement-and-camera-movement/) | 操作と違うカメラの動きは避けるか、切れるようにする |
| G3 | [Meta 移動の快適さ](https://developers.meta.com/horizon/design/locomotion-comfort-usability/)(VR向け) | 動きを予測できるようにする。動かない背景。加速は短く少なく。コマ数を保つ |
| G4 | Apple [Motion](https://developer.apple.com/design/human-interface-guidelines/motion)、[Accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) | 「視差効果を減らす」に従う。毎秒0.2回前後の揺れを続けない |
| G5 | Apple [120Hzへの対応](https://developer.apple.com/documentation/quartzcore/optimizing-iphone-and-ipad-apps-to-support-promotion-displays) | 高いコマ数を保てないなら、低い方で安定させる |
| G6 | [Unity Tunneling Vignette](https://docs.unity3d.com/Packages/com.unity.xr.interaction.toolkit@3.0/manual/tunneling-vignette-controller.html)(VR向け) | 端を暗くする部品。範囲、ぼかし、入りと戻りの時間を調整できる |

G4の「毎秒0.2回」とP1の「1回の方が不快」は、どちらも避ける。G4は続く揺れ全般への注意、P1は2つの速さの比較。

## 開発者の記事と講演
効果を測った実験ではなく、現場の経験。

| | 資料 | 内容 |
|---|---|---|
| D1 | [『カービィのエアライダー』](https://www.gamespark.jp/article/2025/11/20/159711.html) | 画面に固定した枠線と中央線、傾きと揺れの切り替え、距離。「なし、弱め、強め」でまとめて選べる |
| D2 | [『エースコンバット7』CEDEC 2019](https://www.itmedia.co.jp/news/article/1909/04/1190904112/)([2ページ目](https://www.itmedia.co.jp/news/article/1909/04/1190904112/2/)) | 前を飛ぶ味方と、敵の方向の矢印で、次の動きを予測させる。端を暗くする案は不採用 |
| D3 | [井口氏のVR講演](https://www.famitsu.com/news/201508/27086894.html) | コマ数を落とさない。カメラの主導権を奪わない |
| D4 | [三人称カメラの問題と解決](https://www.gamedeveloper.com/design/third-person-camera-view-in-games-a-record-of-the-most-common-problems-in-modern-games-solutions-taken-from-new-and-retro-games) | 自機に正確に付いていくほど酔う。一定の高さを超えた時だけカメラを動かす |

## 読めなかった資料
根拠に使わない。

- **S1** [Stoffregenほか 2014](https://link.springer.com/article/10.1007/s00221-014-3859-3): **タブレットのゲームの酔い**。一番ほしい論文。検索結果の要約では、31%が酔い、端末を傾ける操作より触る操作の方が多かったとされる。サイトが503を返して開けなかった
- **S2** 60コマと120コマの酔いを比べたVRの研究。ほかの論文での紹介しか見ていない
- **S3** [Unreal EngineのVR指針](https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-reality-best-practices-in-unreal-engine): 本文が取り出せなかった

## 次に調べるとよいこと
1. S1の本文
2. スマホの三人称アクションでの、カメラの自動回転と酔い
3. P1の「45度での回転が不快」を受けた、一騎打ちと必殺技の見下ろし角度。**レプロボではまだ対応していない**
4. 自分たちのゲームで、弱めと強めを別の日に遊び比べた記録
