# 地鉄バス時刻表

富山地方鉄道バスの時刻表を、iPhone と PC のブラウザで手軽に見るための Web ページです。
時刻表データは富山地方鉄道が公開している GTFS オープンデータを使い、GitHub Actions が毎週自動で更新します。

## 機能
- 次のバスまで「あと何分」を大きく表示（30秒ごとに自動更新）
- よく使うルートをワンタップで切り替え
  - 八尾線 富山駅→八尾 ／ 八尾→富山駅
  - 新布瀬→富山駅
  - 富山駅→西野番・大場
- 「＋ 今のルートを登録」で自分用のボタンを追加（ブラウザごとに保存）
- 今日・明日・日付指定で、平日／土休日ダイヤを自動で切り替え
- 停留所名は部分一致で検索。「西野番|大場」のように `|` で区切ると複数の停留所を指定できる

## 電車からの乗り継ぎ
「🚃 電車からの乗り継ぎ」で出発駅を選ぶと、富山駅でバスに間に合う電車を調べるリンクが出ます。
- あいの風とやま鉄道：金沢〜呉羽、新富山口〜泊の各駅（乗り換え時間 7分）
- 北陸新幹線：福井・金沢・新高岡・東京・上野・大宮・長野（乗り換え時間 10分）
- バスの一覧をタップすると、そのバスに乗り継ぐ電車を調べる対象に切り替わる
- 電車の時刻は Yahoo!乗換案内（富山駅への到着時刻で検索）と Googleマップで表示する

鉄道の時刻表は自由に使える公開データがないため、アプリには取り込まず外部の乗換案内を開く方式にしている。
駅や乗り換え時間は `docs/index.html` の `STATIONS` で変更できる。

## フォルダ構成
```
docs/index.html               画面（GitHub Pages で公開）
docs/data/timetable.json      時刻表データ（Actions が自動で作る）
scripts/build_timetable.py    GTFS → JSON 変換
.github/workflows/update.yml  毎週の自動更新
```

## 公開の手順
1. GitHub で新しいリポジトリ（例：`chitetsu-bus`）を作り、このフォルダの中身をすべて push する
2. リポジトリの **Settings → Pages** で、Source を「Deploy from a branch」、Branch を `main`、フォルダを `/docs` にして保存する
3. **Actions** タブで「時刻表データ更新」を選び、**Run workflow** で1回実行する（初回のデータ作成）
4. 数分後に `https://<ユーザー名>.github.io/chitetsu-bus/` を開くと表示される
5. iPhone では Safari で開き、共有ボタン →「ホーム画面に追加」でアプリのように使える

## よく使うルートを変えたいとき
`docs/index.html` の先頭近くにある `PRESETS` を書き換えます。

```js
{ label: "ボタンの名前", from: "乗る停留所", to: "降りる停留所", route: "路線名の一部（空欄可）" },
```

## 手元のPCで試すとき
```
python scripts/build_timetable.py feed.zip docs/data/timetable.json
python -m http.server 8000 -d docs
```
GTFS の feed.zip は https://gtfs-data.jp/ の「富山地方鉄道バス」から入手できます。ブラウザで http://localhost:8000/ を開いてください。

## 注意
- 遅れや運休は反映していません（予定時刻のみ）
- 停留所は同じ名前ののりばを1つにまとめて扱います
