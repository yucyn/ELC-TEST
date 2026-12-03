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

## 本機 CAD、Blender 與 Radiance 試跑

Blender 4.5.17 LTS 已從共用場景建立六個朝內的表面和燈具位置標記。重新開啟 .blend 驗證了表面數、公制單位及 CAD 雜湊。Radiance 使用同一批六面、原廠 IES 和九個指定測點。ies2rad 提示燈色型別缺失，採預設。rtrace 以法向入射照度模式和五次環境反射計算。詳細參數、SHA-256 和版本見 run.json。Radiance 發行包標為 rad6R0P3，rtrace 實際回報 6.1a / 84f888ec65。

九點照度如下。列順序由南至北，欄順序由西至東。

| 測點列 | 西 lx | 中 lx | 東 lx |
| --- | ---: | ---: | ---: |
| 南 | 25.42 | 65.75 | 25.47 |
| 中 | 62.98 | 505.50 | 63.05 |
| 北 | 25.39 | 65.72 | 25.46 |

九點平均 96.08 lx，最小 25.39 lx，最小／平均 0.264。

## 本機九點逐點比對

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

在有 Phase 1 套件的 Windows 環境執行 python benchmark/prepare.py <DXF> <IES> <輸出目錄>。程式驗證原檔雜湊，輸出 scene.json 與 points.csv。使用 python benchmark/candidate.py scene.json <IES> <Phase 1 engines 目錄> <新的試算輸出目錄> 可重跑 Blender 與 Radiance。兩款引擎均有對齊的實際結果後，執行 python benchmark/compare.py scene.json dialux.csv radiance.csv。比對器以點 ID 及 1 mm 座標容差對齊結果，檢查法向、重複與缺漏，計算偏差、MAE、RMSE、最大絕對誤差及均勻度。1 mm 是資料對位容差。固定車庫的照度回歸門檻見下方主分支驗收。已驗證比對器會拒絕缺少 lux 欄的測點清單。

DIALux 值圖轉換指令為 python benchmark/dialux_chart.py scene.json DIALux-Value-Chart.dxf benchmark/dialux-review.json dialux.csv。review 記錄 EVO、DXF 雜湊及經目視核對的值圖標籤；比對 JSON 記錄共用場景及雙方 CSV 雜湊。

## Phase 1 主分支完整 Windows 驗收

2026-11-30 在 `main` 的 PR #1 合併提交 `dfe653abfd176c7655cbecb4f12c2bea2d947cdd` 手動觸發 **Spatial Core Windows #4**。GitHub 託管 Windows runner 的 `checks` 與 `verified-engines` 均成功，`bishop-overland-garage-v1` 九點全數通過。以下為此次託管執行結果，前段保留本機試跑紀錄。

[合併提交](https://github.com/yucyn/ELC-TEST/commit/dfe653abfd176c7655cbecb4f12c2bea2d947cdd) · [Windows CI #4](https://github.com/yucyn/ELC-TEST/actions/runs/46389826513) · [驗收產物](https://github.com/yucyn/ELC-TEST/actions/runs/46389826513/artifacts/15361399283)

### 車庫 3D 預覽

[取得可旋轉的車庫 3D 預覽](https://raw.githubusercontent.com/yucyn/ELC-TEST/e88184e1dfe89204fca5cc0a59147773af14edb3/integration-lab/benchmark/garage-preview.html) · [GitHub 檔案頁](garage-preview.html)

將連結另存為 `garage-preview.html`，再用瀏覽器開啟。可拖曳車庫或使用滑桿旋轉，也可切換至俯視。L01 標示燈具配光中心（Z = 2.65 m），P11–P33 標示 0.80 m 工作面的九個測點。選取測點可同步定位表格，查看 DIALux、Radiance 與差值（Radiance 減 DIALux）。預覽使用本次 Windows CI #4 的驗收數據。

### 九點結果

差值為 Radiance 減 DIALux。顯示值取至小數第三位，驗收使用未四捨五入的運算值。

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 26 | 25.381 | -0.619 | 3.0 | 通過 |
| P12 | 67 | 65.748 | -1.252 | 3.0 | 通過 |
| P13 | 26 | 25.387 | -0.613 | 3.0 | 通過 |
| P21 | 64 | 62.977 | -1.023 | 3.0 | 通過 |
| P22 | 502 | 505.460 | +3.460 | 8.0 | 通過 |
| P23 | 64 | 63.023 | -0.977 | 3.0 | 通過 |
| P31 | 26 | 25.416 | -0.584 | 3.0 | 通過 |
| P32 | 67 | 65.626 | -1.374 | 3.0 | 通過 |
| P33 | 26 | 25.364 | -0.636 | 3.0 | 通過 |

| 指標 | 結果（lx） | 原允收門檻（lx） |
| --- | ---: | ---: |
| 平均偏差 | -0.402 | 絕對值 ≤ 1.5 |
| MAE | 1.171 | ≤ 2.5 |
| RMSE | 1.450 | ≤ 3.0 |

最大單點絕對差為 P22 的 3.460 lx，通過該點 8.0 lx 的上限。比對器檢查了九個測點 ID、法向與 1 mm 座標容差。已核對產物 ZIP 與執行清單的 SHA-256，Radiance 清單與 Benchmark 均對應原先鎖定的輸入。

| 驗證資料 | SHA-256 |
| --- | --- |
| 原廠 IES | `7d957b2be42834714567e69d029586c03bc39cfc10768937455170259b2d012c` |
| DIALux 參考 CSV | `d5b5021b77d268370eafb581452804126ecfa357f630a6112af68dd98a46ae80` |
| Spatial Core 1.0 場景 | `ce543134ad6b12b26f3647516c2bd994d2eed2689cba9ceca096b573fb924876` |
| 託管產物 ZIP | `bde8d85139fc27639fbaa416b263b1149969eaad58e2f0accf559683b526c307` |

### 重現此次驗收

- **GitHub Actions**：在 `Spatial Core Windows` 選擇 `Run workflow` 並使用 `main`。若要重現這份報告，先確認 `main` 指向上述合併提交。完整工作從既有 `ELC_GARAGE_IES_BASE64` secret 取得鎖定 IES。完成後下載 `spatial-core-garage`，核對 `benchmark.json`、`run.json` 與 `radiance/manifest.json`。
- **本機 Windows**：切到上述合併提交，使用 CPython 3.13.3 x64。將固定版 DXF 與原始 IES 放入 `benchmark-inputs/`，檔名及雜湊依 [sources.json](sources.json)。在儲存庫根目錄執行下列 PowerShell。DIALux 參考 CSV 由儲存庫中的鎖定檔提供。

```powershell
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
$env:PYTHONPATH = 'integration-lab/benchmark;integration-lab/spatial-core'
& $python -m pip install --only-binary=:all: --require-hashes -r integration-lab/requirements-win-cp313.lock -r integration-lab/spatial-core/schema-deps-win-cp313.lock
& $python integration-lab/bootstrap.py --engines engines
& $python -X utf8 -m unittest discover -s integration-lab/spatial-core -p 'test_*.py' -v
& $python -X utf8 integration-lab/spatial-core/run_garage.py --cad benchmark-inputs/garage.dxf --ies benchmark-inputs/panel.ies --engines engines --out benchmark-run
```

### 已知限制

- 本次門檻適用這個固定車庫的跨引擎回歸。DIALux 參考取自原生 DXF 值圖，解析度為 1 lx；房高、反射率及封閉門狀態採基準設定，尚無現場量測。
- Worker 支援單一凸形封閉空間、單一向下燈具及純電光，維護係數與光輸出倍率固定為 1。AI 候選尚未進入正式計算。
- GitHub Actions 使用凍結的 DIALux 參考 CSV。若重新取得 IES，原廠回傳檔的日期欄位可能改變，重現時須核對原始位元組雜湊。

## Phase 1 主分支單燈與雙燈 Windows 驗收（CI #16）

2026-12-02 在 `main` 的 PR #3 合併提交 `2857b64321b22f69ae5f4d05f2035d478c83ac93` 手動執行完整 Windows 驗收。基礎檢查及兩個 `verified-engines` 工作皆成功。兩案沿用同一份鎖定的 Signify IES，單燈使用原九點 DIALux 基準，雙燈使用含燈間測點 P24 的十點基準。

[合併提交](https://github.com/yucyn/ELC-TEST/commit/2857b64321b22f69ae5f4d05f2035d478c83ac93) · [Windows CI #16](https://github.com/yucyn/ELC-TEST/actions/runs/46834507520) · [雙燈工程報告與重現步驟](garage-dual-verification.md)

逐點數值取自兩份 GitHub Actions 產物的 `benchmark.json`。差值為 Radiance 減 DIALux，單位為 lx。表格顯示至小數第三位，允收判定採原始精度。

| 案例 | 測點通過 | 平均偏差（lx） | MAE（lx） | RMSE（lx） | 驗收產物 |
| --- | ---: | ---: | ---: | ---: | --- |
| 單燈 | 9／9 | −0.403 | 1.164 | 1.443 | [spatial-core-garage](https://github.com/yucyn/ELC-TEST/actions/runs/46834507520/artifacts/15582015833) |
| 雙燈 | 10／10 | −0.835 | 1.519 | 1.629 | [spatial-core-garage-dual](https://github.com/yucyn/ELC-TEST/actions/runs/46834507520/artifacts/15580519586) |

兩案的平均偏差絕對值、MAE、RMSE 門檻分別為 1.5、2.5、3.0 lx，皆通過。

### 單燈九點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 26 | 25.382 | −0.618 | 3.00 | 通過 |
| P12 | 67 | 65.665 | −1.335 | 3.00 | 通過 |
| P13 | 26 | 25.340 | −0.660 | 3.00 | 通過 |
| P21 | 64 | 63.067 | −0.933 | 3.00 | 通過 |
| P22 | 502 | 505.424 | +3.424 | 8.00 | 通過 |
| P23 | 64 | 62.966 | −1.034 | 3.00 | 通過 |
| P31 | 26 | 25.445 | −0.555 | 3.00 | 通過 |
| P32 | 67 | 65.643 | −1.357 | 3.00 | 通過 |
| P33 | 26 | 25.438 | −0.562 | 3.00 | 通過 |

### 雙燈十點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 64 | 62.322 | −1.678 | 3.00 | 通過 |
| P12 | 103 | 100.669 | −2.331 | 3.00 | 通過 |
| P13 | 64 | 62.331 | −1.669 | 3.00 | 通過 |
| P21 | 274 | 273.657 | −0.343 | 5.48 | 通過 |
| P22 | 586 | 587.272 | +1.272 | 8.00 | 通過 |
| P23 | 273 | 273.726 | +0.726 | 5.46 | 通過 |
| P31 | 64 | 62.338 | −1.662 | 3.00 | 通過 |
| P32 | 103 | 100.726 | −2.274 | 3.00 | 通過 |
| P33 | 64 | 62.188 | −1.812 | 3.00 | 通過 |
| P24 | 589 | 590.426 | +1.426 | 8.00 | 通過 |

### 驗收資料溯源

已核對下載 ZIP 的 SHA-256 與 GitHub 登錄值、兩案 Radiance 清單中的 IES 雜湊，並從逐點值重算三項指標。

| 資料 | SHA-256 |
| --- | --- |
| 原廠 IES | `7d957b2be42834714567e69d029586c03bc39cfc10768937455170259b2d012c` |
| 單燈 DIALux 參考 CSV | `d5b5021b77d268370eafb581452804126ecfa357f630a6112af68dd98a46ae80` |
| 單燈驗收 ZIP | `c6f8a3a604d4d570d2d7474b210d047f76193993bd6bf1a8ca89872647a94dbe` |
| 雙燈 DIALux 參考 CSV | `771f7db6d7fb218762dece2feedbf6960803c37d1d9a8dd4230771cc338b1d2f` |
| 雙燈驗收 ZIP | `4f12b3534bf99bb5a340f404639c0865639c241d540f3555d5fb8ca33415f61f` |

## Phase 1 主分支完整 Windows 重跑（CI #20）

2026-12-02 在 `main` 的文件 PR #4 合併提交 `f6688dce932726fb52d0f27e95d071086ee57743` 手動觸發完整驗收。基礎檢查與單燈、雙燈兩個 `verified-engines` 工作均通過。兩案沿用 CI #16 所列的原廠 IES、各自的 DIALux 參考 CSV 與允收門檻。

[合併提交](https://github.com/yucyn/ELC-TEST/commit/f6688dce932726fb52d0f27e95d071086ee57743) · [Windows CI #20](https://github.com/yucyn/ELC-TEST/actions/runs/46841929091)

| 案例 | 測點通過 | 平均偏差（lx） | MAE（lx） | RMSE（lx） | 驗收產物 |
| --- | ---: | ---: | ---: | ---: | --- |
| 單燈 | 9／9 | −0.374 | 1.140 | 1.429 | [spatial-core-garage](https://github.com/yucyn/ELC-TEST/actions/runs/46841929091/artifacts/15584383189) |
| 雙燈 | 10／10 | −0.857 | 1.551 | 1.651 | [spatial-core-garage-dual](https://github.com/yucyn/ELC-TEST/actions/runs/46841929091/artifacts/15585945659) |

逐點數值取自兩份驗收產物的 `benchmark.json`。差值為 Radiance 減 DIALux，顯示值取至小數第三位，允收使用原始精度。兩案平均偏差絕對值、MAE 和 RMSE 的門檻分別為 1.5、2.5 和 3.0 lx。

### CI #20 單燈九點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 26 | 25.454 | −0.546 | 3.00 | 通過 |
| P12 | 67 | 65.675 | −1.325 | 3.00 | 通過 |
| P13 | 26 | 25.407 | −0.593 | 3.00 | 通過 |
| P21 | 64 | 63.066 | −0.934 | 3.00 | 通過 |
| P22 | 502 | 505.448 | +3.448 | 8.00 | 通過 |
| P23 | 64 | 62.985 | −1.015 | 3.00 | 通過 |
| P31 | 26 | 25.443 | −0.557 | 3.00 | 通過 |
| P32 | 67 | 65.788 | −1.212 | 3.00 | 通過 |
| P33 | 26 | 25.367 | −0.633 | 3.00 | 通過 |

### CI #20 雙燈十點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 64 | 62.353 | −1.647 | 3.00 | 通過 |
| P12 | 103 | 100.595 | −2.405 | 3.00 | 通過 |
| P13 | 64 | 62.338 | −1.662 | 3.00 | 通過 |
| P21 | 274 | 273.543 | −0.457 | 5.48 | 通過 |
| P22 | 586 | 587.237 | +1.237 | 8.00 | 通過 |
| P23 | 273 | 273.855 | +0.855 | 5.46 | 通過 |
| P31 | 64 | 62.214 | −1.786 | 3.00 | 通過 |
| P32 | 103 | 100.731 | −2.269 | 3.00 | 通過 |
| P33 | 64 | 62.187 | −1.813 | 3.00 | 通過 |
| P24 | 589 | 590.374 | +1.374 | 8.00 | 通過 |

### CI #20 產物核對

已核對兩份 ZIP 的 SHA-256、Radiance 清單中的 IES 雜湊與各案 DIALux 參考 CSV 雜湊，並由逐點照度重算三項彙總指標。

| 資料 | SHA-256 |
| --- | --- |
| 單燈驗收 ZIP | `6f5d00d3037ba71cd2da8fef277a8d6254bc046ef6a1775420c7f28c96909cbc` |
| 雙燈驗收 ZIP | `1aca73447d27ec0c549c5b4b35aa0c71fd5e3f601499519f65e568ca09b9a403` |

## Phase 1 主分支完整 Windows 重跑（CI #24）

2026-12-02 在 `main` 的文件 PR #5 合併提交 `89c7d2be3beeb6ac7064e28c2522b980005075a9` 手動執行完整 Windows 驗收。基礎檢查及單燈、雙燈兩個 `verified-engines` 工作均通過。兩案沿用已鎖定的原廠 IES、各自的 DIALux 參考 CSV 與允收門檻。

[合併提交](https://github.com/yucyn/ELC-TEST/commit/89c7d2be3beeb6ac7064e28c2522b980005075a9) · [Windows CI #24](https://github.com/yucyn/ELC-TEST/actions/runs/46857105340)

| 案例 | 測點通過 | 平均偏差（lx） | MAE（lx） | RMSE（lx） | 驗收產物 |
| --- | ---: | ---: | ---: | ---: | --- |
| 單燈 | 9／9 | −0.385 | 1.141 | 1.424 | [spatial-core-garage](https://github.com/yucyn/ELC-TEST/actions/runs/46857105340/artifacts/15590628717) |
| 雙燈 | 10／10 | −0.884 | 1.554 | 1.668 | [spatial-core-garage-dual](https://github.com/yucyn/ELC-TEST/actions/runs/46857105340/artifacts/15590529715) |

逐點數值取自兩份驗收 ZIP 中的 `benchmark.json`。差值為 Radiance 減 DIALux。表格顯示至小數第三位，允收判定使用原始精度。兩案平均偏差絕對值、MAE、RMSE 的門檻分別為 1.5、2.5、3.0 lx。

### CI #24 單燈九點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 26 | 25.392 | −0.608 | 3.00 | 通過 |
| P12 | 67 | 65.694 | −1.306 | 3.00 | 通過 |
| P13 | 26 | 25.492 | −0.508 | 3.00 | 通過 |
| P21 | 64 | 62.991 | −1.009 | 3.00 | 通過 |
| P22 | 502 | 505.400 | +3.400 | 8.00 | 通過 |
| P23 | 64 | 63.021 | −0.979 | 3.00 | 通過 |
| P31 | 26 | 25.467 | −0.533 | 3.00 | 通過 |
| P32 | 67 | 65.680 | −1.320 | 3.00 | 通過 |
| P33 | 26 | 25.398 | −0.602 | 3.00 | 通過 |

### CI #24 雙燈十點結果

| 測點 | DIALux（lx） | Radiance（lx） | 差值（lx） | 絕對差上限（lx） | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 64 | 62.189 | −1.811 | 3.00 | 通過 |
| P12 | 103 | 100.658 | −2.342 | 3.00 | 通過 |
| P13 | 64 | 62.067 | −1.933 | 3.00 | 通過 |
| P21 | 274 | 273.573 | −0.427 | 5.48 | 通過 |
| P22 | 586 | 587.221 | +1.221 | 8.00 | 通過 |
| P23 | 273 | 273.640 | +0.640 | 5.46 | 通過 |
| P31 | 64 | 62.274 | −1.726 | 3.00 | 通過 |
| P32 | 103 | 100.679 | −2.321 | 3.00 | 通過 |
| P33 | 64 | 62.372 | −1.628 | 3.00 | 通過 |
| P24 | 589 | 590.487 | +1.487 | 8.00 | 通過 |

### CI #24 產物核對

已核對兩份 ZIP 的 SHA-256、Radiance 清單中的 IES 雜湊及各案 DIALux 參考 CSV 雜湊，並由逐點照度重算三項指標。

| 資料 | SHA-256 |
| --- | --- |
| 單燈驗收 ZIP | `3f4d2ff53138f4637be01877bc18b2203118a02586000cd0f34c1a7ed10a16d5` |
| 雙燈驗收 ZIP | `4d459d905c26bdcbc17f323bf2bc3807c274e2a6de883215396ac9162a571b54` |
