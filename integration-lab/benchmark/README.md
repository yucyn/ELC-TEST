# Bishop–Overland 車庫照度基準

## 實案輸入

- CAD 採 JSCAD 樣本庫的 Bishop–Overland 建築平面圖。固定 commit README 宣告樣本庫預設採 MIT，圖檔目錄未發現個別例外。README 所連的獨立 LICENSE 檔目前回傳 404。未確認該建物的竣工狀態，下載包不附原始圖面。 [固定版圖面](https://github.com/jscad/sample-files/blob/f6f6485e7286a50c4c304d697be9cc9f7e64beb6/dxf/dxf-parser/floorplan.dxf) · [授權聲明](https://github.com/jscad/sample-files/blob/f6f6485e7286a50c4c304d697be9cc9f7e64beb6/README.md#license)
- 原廠配光使用 Signify / Philips RC132V G6 36S/UE840 PSD W60L60 OC（911401800287），IES 試驗編號 LVC2240324。原廠頁面提供照明規劃下載，配光檔保留在本機工作區。 [原廠產品及配光](https://www.signify.com/en-za/prof/indoor-luminaires/recessed/philips-coreline-panel-gen6/911401800287_EU/product)

原始檔名稱與 SHA-256 見 sources.json。Signify API 產出的 IES 文字包含日期，本次以實際下載的位元組雜湊為準。重抓時若雜湊不同，先比對 IES 原檔及變更原因，再決定是否建立新的基準版本。

## CAD 萃取及場景

外框採已核對的 CAD 內牆、門檻以及房間標註 handle。CAD 標頭 INSUNITS=4（mm），但實際差值 254 × 250 單位與標註 21'2 × 20'10 一致，按英吋換算。場景原點為車庫內側西南角，寬 6.4516 m、深 6.3500 m、面積 40.96766 m²。從已核對的圖層及 handle 取數，適用此固定檔案。

基準採矩形空間，頂高 2.70 m。車庫門及通往住宅的門皆為關閉且不透光，門平面採同牆反射條件。天花、牆、地板反射率依序為 70%、50%、20%。單一燈具的配光中心在 (3.2258, 3.1750, 2.6500) m，向下。關閉日光，維護係數與配光倍率皆為 1.0。工作面高 0.80 m，依點位 CSV 建立 9 個向上的水平照度點。頂高、反射率、裝燈位置與關閉門狀態為本次基準設定。

## DIALux evo 同案基準

使用 DIALux evo 13.0 x64（5.13.0.9626），匯入同一份 Signify IES。將車庫的東側兩個內框頂點輸入為 X = 6.4516 m，DXF 平面輸出反查驗證矩形內框為 6.4516 × 6.3500 m。室高 2.700 m。燈具配光中心設於 (3.2258, 3.1750, 2.6500) m，旋轉三軸為 0°。DIALux 的匯入外殼高為 0.100 m，故其放置／安裝參考高顯示 2.750 m，配光中心高於 0.800 m 工作面 1.850 m；Radiance 使用配光中心定位。天花、牆、地板反射率確認為 70%／50%／20%，維護係數改為 1.00。燈群輸出 100%，日光關閉。

新增水平計算面，中心為 (3.2258, 3.1750, 0.8000) m，尺寸與內框一致。採垂直於面的照度、零高度偏移、固定 X/Y 各 3 點且不在邊緣配置。使用 DIALux 的 Plans → Value Charts 匯出 DXF，從值圖向量字形逐一抄錄整數 lx，從 DLX_CALC 圖層的幾何點標記取 XY，Z 與法向取已核對的專案設定。DXF 的 INSUNITS=1 標頭與實際輸出座標不一致，依匯出內框的 6.4516 × 6.3500 數值確認座標為公尺。請以 Calculation surface 1 的九個點比對；專案另有一個預設工作面，網格與範圍不同。

## CAD、Blender 與 Radiance 試跑

Blender 4.5.17 LTS 已從共用場景建立六個朝內的表面和燈具位置標記。重新開啟 .blend 驗證了表面數、公制單位及 CAD 雜湊。Radiance 使用同一批六面、原廠 IES 和九個指定測點。ies2rad 提示燈色型別缺失，採預設。rtrace 以法向入射照度模式和五次環境反射計算。詳細參數、SHA-256 和版本見 run.json。Radiance 發行包標為 rad6R0P3，rtrace 實際回報 6.1a / 84f888ec65。

九點照度如下。列順序由南至北，欄順序由西至東。

| 測點列 | 西 lx | 中 lx | 東 lx |
| --- | ---: | ---: | ---: |
| 南 | 25.42 | 65.75 | 25.47 |
| 中 | 62.98 | 505.50 | 63.05 |
| 北 | 25.39 | 65.72 | 25.46 |

九點平均 96.08 lx，最小 25.39 lx，最小／平均 0.264。

## 九點逐點比對

九個 ID 均一對一配對，最大座標差 0.0006 mm（容差 1 mm）。差值定義為 Radiance 減 DIALux。

| 測點 | DIALux lx | Radiance lx | 差值 lx |
| --- | ---: | ---: | ---: |
| P11 | 26 | 25.42 | -0.58 |
| P12 | 67 | 65.75 | -1.25 |
| P13 | 26 | 25.47 | -0.53 |
| P21 | 64 | 62.98 | -1.02 |
| P22 | 502 | 505.50 | +3.50 |
| P23 | 64 | 63.05 | -0.95 |
| P31 | 26 | 25.39 | -0.61 |
| P32 | 67 | 65.72 | -1.28 |
| P33 | 26 | 25.46 | -0.54 |

九點平均 DIALux 96.44 lx、Radiance 96.08 lx。平均偏差 −0.36 lx、MAE 1.14 lx、RMSE 1.44 lx；最大絕對差 3.50 lx，位於 P22。

DIALux 值圖解析度為 1 lx，指標以匯出的整數值計算。本案例完成兩套軟體的同案數值比對。場景採假設反射率及封閉車庫，尚無實測或預先核定的照度差異允收門檻。

## 重現與比對

在有 Phase 1 套件的 Windows 環境執行 python benchmark/prepare.py <DXF> <IES> <輸出目錄>。程式驗證原檔雜湊，輸出 scene.json 與 points.csv。使用 python benchmark/candidate.py scene.json <IES> <Phase 1 engines 目錄> <新的試算輸出目錄> 可重跑 Blender 與 Radiance。兩款引擎均有對齊的實際結果後，執行 python benchmark/compare.py scene.json dialux.csv radiance.csv。比對器以點 ID 及 1 mm 座標容差對齊結果，檢查法向、重複與缺漏，計算偏差、MAE、RMSE、最大絕對誤差及均勻度。1 mm 是資料對位容差，照度允收門檻仍待定。已驗證比對器會拒絕缺少 lux 欄的測點清單。

DIALux 值圖轉換指令為 python benchmark/dialux_chart.py scene.json DIALux-Value-Chart.dxf benchmark/dialux-review.json dialux.csv。review 記錄 EVO、DXF 雜湊及經目視核對的值圖標籤；比對 JSON 記錄共用場景及雙方 CSV 雜湊。
