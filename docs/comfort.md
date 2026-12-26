# 画面酔いを防ぐ決まり

2026年12月26日、ユーザーの指示(開発者の記事、公式資料、論文を大量に読んで実施する)でまとめた。カメラ、演出、設定を変える時は、先にここを読む。

- 試作: `prototype/stage1.html` の `CMF`(強さごとの値)、`calm`、`visual`
- Unity用: `packages/com.replobo.core/Runtime/ComfortCamera.cs`(値と計算は試作と同じ)
- 確かめ方: `node prototype/test/camera.js 60 1` と `cd core-tests/Tests && dotnet test`

**数字は、酔いの原因になりやすい動きが減ったことを示すだけ。人が酔わなくなったかは、実機で遊ぶまで分からない。**

## 決まり
| # | 決まり | 根拠 | 実装 |
|---|---|---|---|
| 1 | カメラを自機の細かい上下に付いていかせない | A1、B3、C4 | 高さの遊び(`dead`)。幅の中はゆっくり、超えた分だけ付いていく |
| 2 | 指で動かしていない時の回転は、遅く、上限を付ける | A3、A4、B1、B2 | `auto` `fol` `ult`。指で見回す間は制限しない |
| 3 | 画面を横に傾けない | A3、C1 | 一騎打ちは常に水平。飛行は水平に戻る速さに上限 |
| 4 | 画面に固定した枠と水平の線を出す | A2、B3、C1 | `#rest`。弱めは角と短い線、強めは枠と長い線 |
| 5 | 次にカメラが動く方向を先に見せる | B3、C2 | 一番近い敵の矢印、「敵を向く」 |
| 6 | 見る場所を画面の中に作る | A1、A6、C2 | 照準の輪、敵の枠。敵と自機を画面から出さない |
| 7 | 揺れ、にじみ、流れる塵、画角の変化は、弱くでき、切れるようにする | B1、B2、C1 | `sh` `dust` `fov`。揺れは「なし」も選べる |
| 8 | 演出でカメラを奪わない。使う時は回り込みを小さく | B1、C3 | 変形と必殺技の回り込み(`orb`)。強めでは回らない |
| 9 | 端を暗くするのは補助。計器や敵を隠さない | A7、C2 | `vg`。強めでも6割まで |
| 10 | コマ数を一定に保つ | B3、B4、C3 | `pace`。保てなければ画質、次に60コマへ下げる |
| 11 | 設定は「なし、弱め、強め」で一度に選べる。iPhoneの「視差効果を減らす」が入っていれば強めで始める | B4、C1 | `OPT.cmf` |
| 12 | カメラの距離を選べるようにする | B1、C1 | `dst`。標準と遠い |
| 13 | 画面から離れることと、休むことを案内する。1回の戦いは短く | A1、A3、C1 | 「操作を見る」。1戦60〜90秒は5分より十分短い |

## 強さごとの値
角度は毎秒。C#と試作が違うとテストが失敗する。

| 値 | なし | 弱め(初期設定) | 強め |
|---|---|---|---|
| 自動で回る上限 | 54度 | 54度 | 34度 |
| 必殺技中の上限 | 69度 | 52度 | 34度 |
| 向きへの追従 | 46度 | 46度 | 29度 |
| 高さの遊び | 0 | 2.2 | 3.4 |
| 飛行の旋回 | 1倍 | 1倍 | 0.8倍 |
| 端の暗さ | 0 | 4割 | 6割 |
| 流れる塵 | 1倍 | 0.7倍 | 0.25倍 |
| 加速で広がる画角 | 1倍 | 0.5倍 | なし |
| 演出の回り込み | 1倍 | 0.6倍 | なし |
| 画面の揺れ | 設定どおり | 設定どおり | なし |
| カメラの距離 | 1倍 | 1倍 | 1.12倍 |

## 直す前との比較
自動操縦、毎秒60コマ、乱数4通りの合計。回転は度/秒、縦揺れは画面の縦に対する%。左が上位10%、右が上位1%の値。

| 場面 | 項目 | 直す前 | 弱め | 強め |
|---|---|---|---|---|
| 一騎打ち | 回転 | 43 / 54 | 36 / 53 | 24 / 34 |
| 一騎打ち | 縦揺れ | 16 / 33 | 12 / 27 | 9 / 24 |
| 必殺技 | 回転 | 37 / 60 | 29 / 52 | 34 / 34 |
| 変形 | 回転 | 42 / 50 | 31 / 36 | 13 / 16 |
| 飛行 | 回転 | 60 / 83 | 60 / 83 | 51 / 66 |

- 一騎打ちで画面に映っている時間は、弱めと強めのどちらも、敵100%、自機99%
- **飛行は、弱めだと回転がほとんど変わらない**。端の暗さ、塵、枠だけの対策になる。飛行で酔う人には強めを勧める
- 試したがやめた案: 飛行の旋回を世界の縦軸で行う(水平からのずれの中央値は減ったが、画面が傾く速さの上位1%が毎秒39度から52度に悪化した)

## 読んだ資料
**結果の数値、限界、読んだ範囲まで含めた文献集は `docs/comfort-sources.md`**。ここは決まりの根拠だけ。

論文の多くはVRゴーグルの研究で、スマホにそのまま当てはまるとは限らない。普通の画面の実験を重く見た。

### A. 論文(読んだ範囲は文献集に書いた)
| | 資料 | 条件 | 分かったこと |
|---|---|---|---|
| A1 | [太田ほか「TVゲームによって引き起こされる3D酔いの評価」2004](https://www.jstage.jst.go.jp/article/tvrsj/9/4/9_KJ00007553995/_pdf)(早稲田大学とセガ) | **16型の普通の画面**、8人 | 毎秒1回の揺れは0.2回より不快。画面から離れると不快が減る。不快さは「眼が動く感覚」と強く関係する。見る物があると楽と答えた人が8人中6人(点数の差は出ていない)。見下ろす角度45度での回転が最も不快(**未対応**) |
| A2 | [Hemmerichほか 2020](https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2020.582095/full) | VR、星の中を飛ぶ映像、22人 | 現実の水平に固定した線だけが酔いを減らした。十字の印と、映像と一緒に動く線は効かない。差は小さい |
| A3 | [Lo、So 2001](https://www.ieda.ust.hk/dfaculty/so/pdf/Lo+So-2001-AE.pdf) | VR、16人、毎秒30度の揺れ | 縦、横、傾きのどの回転でも酔いが増え、軸による差は確認できない。5分を超えると増える |
| A4 | [Kim、Park 2020](https://www.mdpi.com/2076-3417/10/21/7808) | VR、16人 | 酔い始める速さは、縦の回転が毎秒約15度、横が約18度(この差は確実ではない)。上下移動は左右移動より低い速さで始まる |
| A5 | [So、Lo、Ho 2001](https://www.ieda.ust.hk/dfaculty/so/pdf/So-et-al-2001a-HumanFactors.pdf) | VR、96人 | 移動の速さは毎秒3mから10mまで酔いを増やし、10から59mは横ばい。**飛行速度をさらに下げても効果は小さい見込み。回転を減らす方を優先する** |
| A6 | [照準の効果 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8323020/) | VRの射撃ゲーム、32人 | 自分で操作する時に、画面の30%の大きさの照準で酔いが減った |
| A7 | [下側を残す視野制限 2021](https://par.nsf.gov/servlets/purl/10343217)、[視野制限で差が出なかった例](https://arxiv.org/pdf/2403.07992)、[小さな視野でも錯覚が起きる](https://pmc.ncbi.nlm.nih.gov/articles/PMC10521291/) | VRほか | 端を隠すと楽になる結果と、差がない結果がある。ごく小さな範囲の動きでも、自分が動く錯覚は起きる |
| A8 | [VRCockpit](https://arxiv.org/pdf/2205.07041) | VRのレースと射撃 | 周りに平らな小窓を並べて囲むと、没入感を落とさず吐き気を減らせた。合計点の差はレースでは確認できない |

### B. 公式の指針
| | 資料 | 使った内容 |
|---|---|---|
| B1 | [Xbox アクセシビリティ指針 117](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/117) | 揺れ、ぼかし、自動のカメラを切れるようにする。感度、画角、距離を選べるようにする |
| B2 | [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/avoid-or-provide-option-to-disable-any-difference-between-controller-movement-and-camera-movement/) | 操作していないカメラの動き、にじみ、傾きは切れるようにする |
| B3 | [Meta 移動の快適さ](https://developers.meta.com/horizon/design/locomotion-comfort-usability/) | カメラの高さを安定させる。動きを予測できるようにする。動かない背景。加速は短く少なく。コマ数を保つ |
| B4 | Apple [Motion](https://developer.apple.com/design/human-interface-guidelines/motion)、[Accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility)、[120Hz](https://developer.apple.com/documentation/quartzcore/optimizing-iphone-and-ipad-apps-to-support-promotion-displays) | 「視差効果を減らす」に従う。毎秒0.2回前後の揺れを続けない。120コマを保てないなら低い方で安定させる |

### C. 開発者の記事と講演
| | 資料 | 使った内容 |
|---|---|---|
| C1 | [『カービィのエアライダー』の酔い対策](https://www.gamespark.jp/article/2025/11/20/159711.html) | 画面に固定した枠線と中央線、傾きと揺れの切り替え、距離、まとめて選べる「なし、弱め、強め」。画面から離れる |
| C2 | [『エースコンバット7』CEDEC 2019](https://www.itmedia.co.jp/news/article/1909/04/1190904112/) | 敵の方向の矢印で、進む向きを予測させた。端を暗くする案は、計器が見づらく世界観に合わないので不採用 |
| C3 | [井口氏のVR講演(『白猫VRプロジェクト』など)](https://www.famitsu.com/news/201508/27086894.html) | コマ数を落とさない。カメラの主導権を奪わない。三人称のカメラは鈍くてよい |
| C4 | [三人称カメラの問題と解決](https://www.gamedeveloper.com/design/third-person-camera-view-in-games-a-record-of-the-most-common-problems-in-modern-games-solutions-taken-from-new-and-retro-games) | 自機に正確に付いていくほど酔う。一定の高さを超えた時だけ動かす |

### 本文を読めなかったもの(検索結果の要約だけ。根拠にしていない)
- [Stoffregenほか 2014](https://link.springer.com/article/10.1007/s00221-014-3859-3): **タブレットのゲーム**で31%が酔い、端末を傾ける操作より、置いて指で触る操作の方が多かったとされる。スマホに一番近い研究なので、読めたら足す
- 60コマと120コマで酔いに差が出たというVRの研究(まとめ論文からの孫引き)

## Unityのアプリへ入れる手順
**Unityと実機では未確認。** アプリはユーザーのMacにあり、このリポジトリにはまだない。

```csharp
// 描画の毎コマ(LateUpdate)。斬った時の時間停止の間もカメラは止めないので、unscaledDeltaTime を使う
cam.Settings = ComfortSettings.For(level);              // 設定画面の「酔い対策」
cam.UserDistance = far ? 1.18f : 1f;                    // 設定画面の「カメラの距離」
cam.Update(hero, foe, Mathf.Min(Time.unscaledDeltaTime, .04f), lookYaw, lookPitch, looking, inUltimate);
transform.position = new Vector3(cam.Position.X, cam.Position.Y, cam.Position.Z);
transform.rotation = Quaternion.LookRotation(new Vector3(cam.Forward.X, cam.Forward.Y, cam.Forward.Z), Vector3.up);
// 揺れは最後に足し、次のコマの計算へ持ち越さない。cam.Settings.Shake を掛ける。端の暗さは cam.Vignette
```

1. `hero` と `foe` には、計算の1/60秒の値ではなく、`SlowClock.Blend` でならした位置を渡す
2. 戦いの始まりなど、画面が切り替わる時は `cam.Cut()` を呼ぶ
3. カメラの作りが違って置き換えにくい時は、`Comfort.CalmHeight`、`Spring`、`TurnTowards` だけを使う
4. 枠と水平の線は、カメラではなく画面に固定したUI(Screen Space - Overlay)に置く。濃さは `RestFrame`
5. 初めて起動した時、iPhoneの `UIAccessibility.isReduceMotionEnabled` が入っていれば `High` にする(小さなiOS用プラグインが要る見込み)
6. 数値は、アプリの大きさの単位が試作と同じ前提。違う時は、距離と `DeadZone` に倍率を掛ける

## 実機で確かめること
- 弱めで10分、次の日に強めで10分遊ぶ。途中と終わりに、気持ち悪さを0(なし)から20(ひどい)で言う(A2と同じ聞き方)。つらくなったらすぐやめる
- 枠と線が邪魔にならないか。敵を見失わないか
