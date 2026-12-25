# 引き継ぎ書(2026年12月25日 → 次のエージェントへ)

最初に `CLAUDE.md`(決定事項と進め方)、`docs/spec.md`(宇宙版の仕様書)、この文書を読む。`docs/old/` は**旧案(異世界の塔と11人の人物)**なので、今のゲームの説明として読まない。

## 1. いまどこにいるか
- レプロボは、ロボットに変形する機体で宇宙を戦う、iOS向け3Dアクションゲーム。2026年12月25日にユーザーが本採用を決めた
- モードは、RTAモード(ロボの1対1、飛行機のレース)とストーリーモード(艦隊戦と国の育成)の2つ。内容は仕様書
- できているのは、ブラウザで動く、飛行から一騎打ちまでの試作 `prototype/stage1.html` だけ。**1対1の計算はC#でも書いてある(一番下の章)。Unityプロジェクト、iOSアプリ、サーバーは未作成**。主役機アルトの本番用モデルも作り始めた(同じく下の章)
- 試作は面白さと操作感を確かめるためのもの。設計、技、数値は引き継ぎ、本番は作り直す想定
- 最新の作業はブランチ `claude/blissful-goldberg-0v7492` にある(`claude/adoring-thompson-mk327v` の内容も取り込み済み)。**`main` は最初のREADMEだけ**なので、必ずこのブランチから始める

## 2〜4. 決定事項、未決定、次の手順
`docs/spec.md`(【決定】の印と9章)と `docs/plan.md` にまとめたので、そちらを見る。`main` への取り込みとプルリクエストには、ユーザーの了承が必要。

## 5. 試作の読み方(`prototype/stage1.html`)
three.js r160、1ファイル、画像素材なし。1行が長いので、行番号より名前で検索する。

| 名前 | 内容 |
|---|---|
| `PART` `FR` `statOf` | 部品の一覧、型ごとの倍率、性能の計算 |
| `MV` `NEXT` | 技の威力と崩し値、派生技のつながり |
| `AN` | 動き。手の位置、剣の向き、胴と脚の角度を時刻ごとに持つ |
| `rig` `morph` | 腕の計算(手の位置から逆算)、変形。`f=0` が人型、`1` が飛行形態 |
| `BODY` `mech` | 機体の形 |
| `UL` `ultStep` `ultBeam` | 型ごとの必殺技 |
| `flyStep` `morphStep` `duelStep` `foeStep` | 飛行、変形、一騎打ち、ボスの行動 |
| `G` `st` | 進行中の値、画面の状態(title / hangar / fly / morph / duel / end) |
| `LK` `faceE` `marks` | 視点の操作、敵の方へ向く動き、敵の目印とレーダー |
| `GS` `SK` | 速さの設定(標準は時間の進みが0.88倍)、揺れの設定 |
| `HG` | 格納庫の設定。端末の `replabo-hangar` に保存 |
| `PK` `FPH` `AIM` `hitMine` `hitTheirs` | 部位の一覧、敵の部位体力、技と部位の対応、自機と敵の部位破壊 |
| `INV` `RATE` `CAP` `BN` | 所持品(端末の `replabo-parts` に保存)、ガチャの確率、強化の上限、珍しさごとの性能 |

### 移植する時に引き継ぐ主な値
- ボスHP 2,800、自機HP 100。HP半分でボスが強化される
- パリィ受付 0.24秒(特性「見切り」で0.34秒)。白い輪は弾ける、赤い輪は回避する
- 回避の無敵 0.36秒、再使用 0.5秒(装甲と型で変わる)
- レプリカは直前5秒を再現し、威力は55%。自分とレプリカの攻撃が0.35秒以内に重なると共鳴で+22
- 飛行速度は通常34、加速62(酔い対策で48と104から下げた)。飛行で稼いだ必殺ゲージとレプリカを一騎打ちに持ち込む
- 当たった瞬間に短く時間を止める(通常0.06秒、強い技0.12秒)。手応えの要なので必ず移す
- 向きの違いに注意: three.jsは右手系で前が-Z、Unityは左手系で前が+Z

## 6. 動作確認
```
node prototype/test/run.js boss    # 4機でボス戦を自動操縦。撃破時間をそろえる目安
node prototype/test/run.js full    # 飛行から撃破まで
node prototype/test/run.js idle    # 放置して、ボス戦で撃破されるか、飛行で被弾するか
node prototype/test/camera.js 120  # カメラの回転と傾きを測る(60か120)
node prototype/test/run.js shots   # 格納庫の画像を prototype/test/out/ に保存
```
playwrightが必要。CDNに届かない環境では `npm pack three@0.160.0` を展開し、`THREE_JS=<three.min.jsの場所>` を付ける。自動操縦はどの機体も約30〜50秒で撃破する。人が遊んだ時の難しさは分からない。

## 7. つまずいた点
- 飛行の速さと旋回でユーザーが酔った。酔いを防ぐ決まり(仕様書4章)を守る
- 速度を下げても酔いは残った。原因は、水平に戻る傾き(毎秒100度)と、衝突や斬り込みでの急回転。カメラを変えたら `node prototype/test/camera.js` で測り直す(上限は仕様書4章)
- コマ数はHZ(画面)とTG(目標)で管理する(`loop`、`pace`、画質の段階は `LQ`)。1コマごとに決まった量を足す処理は、120コマで速さが変わるので `dt` を使う
- 一時停止画面に説明文を足したら「タイトルへ戻る」が画面の外へ出て、ユーザーが戻れなくなった。画面に物を足したら、横持ちの高さ260まで縮めて、全部のボタンが押せるか確かめる
- 爆発と閃光は、近いと画面が真っ白になる。距離で弱める
- 連打だけでボスが固まり続けないよう、ひるみの上限(`G.ps`)と、攻撃前の耐性を入れてある
- 必殺技の間、レプリカがカメラを塞がないよう、位置を機体ごとに変えてある
- 剣4種と型4種は、強さがそろうように調整済み。1つ変えたら `boss` で測り直す
- 既存のロボット作品に似せない(V字の角、2つ目の顔などを使わない)。スクリーンショットで参考にした作品も、品質だけを基準にする
- 前の2つの試作(`prototype/index.html`、`robot.html`)は記録として残してあり、直さない

## 8. ユーザーとの進め方
- 会話は日本語で、短く平易に。専門用語を避ける
- 質問は1〜2個に絞り、まず動くものか画像を見せる
- 未確認のことは未確認と伝える
- 決定や状況が変わったら、`CLAUDE.md` と関係する文書を同じコミットで更新する

## 本番用の計算部分(C#)
Unityの機能を使わないC#で、1対1の計算をすべて書いてある。Unityの画面とはまだつないでおらず、Unityの中で動くかは未確認(同じ条件の .NET Standard 2.1 と C# 9 で組み上がることは確認済み)。

| ファイル(`packages/com.replobo.core/Runtime/`) | 中身 |
|---|---|
| `DuelSim.cs` | 1/60秒ずつ進む本体。操作、自機、必殺技、レプリカ、弾 |
| `DuelSim.Damage.cs` | ダメージ、崩し値、パリィ、共鳴、部位破壊 |
| `DuelSim.Foe.cs` | 敵の動き |
| `Moves.cs`、`Mech.cs`、`Ultimate.cs`、`FoeSpec.cs` | 技、機体と部品、必殺技、敵の数値 |
| `RtaScore.cs` | RTAモードの点数と、ランキングに送る値 |
| `DuelTypes.cs` | 操作と出来事の形。`SlowClock` は、斬った時のスローと速さの設定 |

- 見た目と音は、毎コマの `Events` を受け取って出す。計算の側は見た目を知らない
- 同じ乱数の種と同じ操作なら、必ず同じ結果になる
- 座標はUnityと同じ左手系。自機は最初 -Z 側にいて、+Z の敵を向く

```
cd core-tests/Tests && dotnet test                                        # 全部で数秒
dotnet test --logger "console;verbosity=detailed" | grep 中央値             # 機体ごとの撃破時間
node prototype/test/values.js > core-tests/Tests/prototype-values.json    # リポジトリの一番上で実行
```

- クラウドに `dotnet` がなければ `apt-get update && apt-get install -y dotnet-sdk-8.0`
- 試作の数値を変えたら `values.js` で書き出し直す。C#の値と違うとテストが失敗する
- 自動操縦での撃破時間の中央値(試作は1機15〜35戦、C#は200戦): アルト 29.5秒と32.0秒、ドルガ 26.3秒と27.4秒、ラピナ 32.3秒と33.2秒、カノープス 40.1秒と40.4秒
- 移す途中で見つけ、試作とC#の両方で直した不具合: (1) 敵が連射の途中で体勢を崩し、その間に左腕が壊れると、敵が攻撃しなくなる。(2) 戦域の端では斬り込みが敵に届かない(敵の範囲を47、自機を54にした)

## 本番用の機体(Blender)
機体の3Dモデルを、Blenderのプログラムで作っている(`art/robot/`)。形の決め方は `docs/mecha-design.md`。アルトは採用済み。味方のほかの3機は、設定画の下敷きとして形だけ作った段階。敵3機は、質感と動きを入れたゲーム用のデータまで作った(下の「敵の3Dデータ」)。アルトの関節の位置と構えの計算は `stage1.html` と同じなので、試作の動きをそのまま当てられる見込み(まだ構え4種でしか確かめていない)。

| ファイル | 中身 |
|---|---|
| `kit.py` | 装甲板、板の継ぎ目、通気口、ノズル、配管などを作る道具 |
| `alto.py`、`dorga.py`、`rapina.py`、`cano.py`、敵の `valg.py`、`rin.py`、`oldo.py` | 各機体の部品の形、寸法(`DIM`)、構え(`POSE`) |
| `foe.py` | 敵に共通の部品(核、あばらの板、なびく帯、手) |
| `rig.py` | 構えから部品の位置を決める計算 |
| `look.py` | 質感、照明、カメラ、背景 |
| `build.py` | 組み立て、構え、描画、書き出し |
| `bake.py` | 敵をゲーム用のGLBにする。質感の焼き付けと、動きの書き出し |
| `finish.py` | 描いた画像のざらつきを取り、光をにじませる |
| `viewer/` | 敵の3Dデータと、それを回して見るページ |

```
apt-get install -y --no-install-recommends blender python3-numpy
blender -b --factory-startup -P art/robot/build.py -- 出力.png --view front --pose ready --size 700x850 --spp 24
blender -b --factory-startup -P art/robot/build.py -- 出力.png --robot dorga --pose ready --fit all --size 900x900
blender -b --factory-startup -P art/robot/build.py -- 出力.png --lite --glb アルト.glb --size 64x64 --spp 1
```

- `--view`: front、right、back、side、low、bust、legs、wing。`--pose`: idle、stand、ready、slash。敵には、部位が壊れた後の broken もある。`--space` で宇宙の背景
- 三角形は、アルトの画像用が約16万、`--lite`(ゲーム用の軽い形)が約7万。1版のGLBはthree.jsで読めることを確認した。**Unityでの表示とiPhoneでの速さは未確認**
- `build.py` のGLBには、塗装のはげと汚れが入らない。敵は `bake.py` で焼き付けた。アルトも同じ方法で作れるが、まだ作っていない(`bake.py` は `MOVE` のある機体用)
- `art/robot/renders/` は、採用されたアルト2版と、敵3機(ユーザーの返事待ち)の画像
- Ubuntu版のBlenderにはノイズ除去がない。画像は `finish.py`(外部の `oidn` を使う)で仕上げる

### 敵の3Dデータ
`art/robot/viewer/` の `valg.glb`、`rin.glb`、`oldo.glb`。

```
blender -b --factory-startup -P art/robot/bake.py -- art/robot/viewer/valg.glb --robot valg --spp 6
python3 -m http.server -d art/robot/viewer 8000     # ブラウザで開く。three.js はネットから読む
```

- 1機あたり約5万三角形、画像は2048角が3枚(色、影と粗さと金属感、凹凸)。質感は、画像を貼った面と、緑に光る核の2つだけ
- 軸は試作と同じ(上が+Y、前が-Z、右が+X)。GLBの標準は前が+Zなので、読み込む側で半回転させる
- 部品は `rig.py` と同じ名前で分かれている。壊れた部位は、各機体の `BROKEN` にある部品を消す
- 動きは `idle`、`attack`、`broken`(壊れた後の待機)。中身は各機体の `MOVE`、息づかいは `rig.py` の `pose_at`。技の時間割は試作の敵とまだ合わせていない
- 外套、袖、裾の揺れはデータに入っていない。2つ目のUV(uが揺れの強さ、vが帯ごとのずれ)を使い、ゲームの側で頂点を動かす。例は `viewer/index.html` の `wave`
- 背中の噴射口は光らせない。緑の光が2つ並ぶと目に見え、「敵の核は1つ」の決まりが崩れるため
- **Unityでの表示とiPhoneでの速さは未確認**

### 設定画
下敷きの立体から、ペンと塗りの絵を描く(`art/concept/`)。`ink.py` が線、影、ハイライト、`pal.py` が機体ごとの色、`sheet.py` が1枚へのまとめ。

```
apt-get install -y fonts-noto-cjk
pip install numpy scipy Pillow OpenEXR oidn
python art/concept/sheet.py 出力先のフォルダ dorga
```

色や線だけを変えた時は `--keep` を付けると、下敷きを作り直さない。1機に1分ほどかかる。
