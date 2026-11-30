# ELC Integration Lab — Phase 1 環境審查與獨立測試

審查日期 2026-11-30，Windows x64、CPython 3.13.3、Node.js 24.0.1。測得 GPU 為 GeForce GTX 1070，尚未驗證舊版 CUDA/PyTorch 相容性。系統提供 WSL 命令，當次未發現可用的 Linux 發行版。DIALux evo 已安裝，執行檔版本為 5.13.0.9626。

## ELC 基線

使用 [yucyn/ELC-TEST](https://github.com/yucyn/ELC-TEST/tree/27673f817e1d8521dc2e5326989e0d97ca134df4) 的 main 提交 27673f817e1d8521dc2e5326989e0d97ca134df4。這是 Excel → Notion 的 Vercel 專案，前端在 public/index.html，共用邏輯在 lib/common.js，Vercel API 在 api/。既有 /api/cad 檢核及補寫 Notion 的燈具 CAD 規格文字。獨立測試全部位於本機 lab/elc-phase-1 分支的 integration-lab/，既有 JS 語法檢查通過，npm test 發現 0 個測試。未連線至部署站或 Notion 執行既有功能。

## 重現方式

在 integration-lab/ 執行以下 PowerShell 指令。選擇可寫入的目錄，保留 Blender 解壓與下載所需空間。正式跑機使用 CPython 3.13 x64；本 lock 檔僅適用 Windows x64 的 CPython 3.13。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r requirements-win-cp313.lock
.\.venv\Scripts\python.exe bootstrap.py --engines engines
.\.venv\Scripts\python.exe -X utf8 smoke.py --engines engines --evidence evidence
```

若 pip 的索引連線失敗，可從對應的 PyPI 固定版本頁取得 lock 中相符的 wheel，置入 wheels/，再以相同安裝指令加上 --no-index --find-links wheels 安裝。bootstrap 驗證官方 ZIP 和上游輸入的 SHA-256。只跑 Radiance 時，在最後一行加上 EngineTests.test_radiance。smoke 每次記錄測試結果，並產生 radiance-points.csv 和 blender-probe.blend。

## 元件、條件與判讀

| 元件 | 安裝、相依與部署評估 | 測試及限制 |
| --- | --- | --- |
| Radiance rad6R0P3 | 官方 Windows ZIP 包含 bin/lib，需設定 RAYPATH。Radiance Software License 2.0 允許再散布，需保留聲明並遵守名稱與公開改進條款。公開版號 6.0.3，該 ZIP 的 rtrace 實際顯示 6.1a，因此以 tag、commit 與 SHA-256 識別。 | 官方倉庫所附 Ledalite 251602SN-12EO、試驗 2100101 的 IES 經 ies2rad、oconv、rtrace 形成逐點 lux。燈種有警告，採預設燈色；此測試使用 IES 轉出的發光面、無室內反射。 |
| LibreDWG 0.15 | Windows x64 ZIP 和隨附 DLL 同目錄。GPL-3.0-or-later。可先以子程序隔離，若交付工具二進位則另行處理 GPL 原始碼和通知義務。 | 上游 AutoCAD 2013 DWG → DXF，解析器回報不支援／不穩定類別，且明確回報 TABLE 轉換資料損失。需逐類比對實案圖元。 |
| ezdxf 1.4.3 | Python ≥3.10，MIT。NumPy、pyparsing、fonttools、typing-extensions。只安裝 DXF 核心 wheel。 | 直接讀上游 DXF，保留實體 handle/layer 及原始單位碼；上游 DXF 與 LibreDWG 試跑輸出分開測。首次讀取有字型格式警告和本機快取寫入限制。 |
| Shapely 2.1.2 | Python ≥3.10、NumPy ≥1.21、GEOS ≥3.9，Windows wheel 隨附 GEOS。Shapely 為 BSD-3-Clause，散布 wheel 時另檢查 GEOS 通知及 LGPL 義務。 | 用已知 12 m² 的四條邊測 polygonize_full 與殘線檢查。僅驗證平面拓樸 API，實案容差與曲線離散化待測。 |
| NumPy 2.3.2 | Python ≥3.11、BSD-3-Clause；x64 wheel 含數值函式庫，散布應保留 wheel 所附第三方聲明。 | 用解析可驗的向量檢查 RMS。 |
| SciPy 1.16.3 | Python ≥3.11、NumPy ≥1.25.2 且 <2.6、BSD-3-Clause；Windows wheel 包裝數值函式庫。 | 用已知最近點與距離檢查 cKDTree。實案 Benchmark 仍須先建立一對一的測點對照。 |
| Blender 4.5.17 LTS | Windows x64 官方 ZIP，自帶 Python。GPL-2.0-or-later；執行獨立 CLI，若再散布 Blender 則遵守其 GPL 通知及原始碼義務。 | 背景模式生成並重新開啟已知 2 m 的立方體，確認尺寸、面數及公制；CAD 房間建模另行驗證。首次啟動有使用者快取拒寫警告。 |
| SymPoint ICLR 2024 | 固定 commit 見 registry。官方說明使用 Python 3.8、PyTorch 1.10/CUDA 11.1、MMCV、Detectron2 及點運算擴充。未確認程式和權重授權，README 同時提供固定版與未固定的 Detectron2 安裝路徑。 | 未下載或執行。待取得授權及鎖定安裝後，用官方已標註 SVG 測圖元級語意與實例，保留模型原始輸出與錯誤。 |
| CADTransformer CVPR 2022 | 程式 MIT。官方環境 Python 3.7.7、CUDA 11.1、PyTorch 1.9、TorchVision 0.10，加上 OpenCV、SciPy 等。HRNet 和預訓練權重需分開審查。FloorPlanCAD 標註為 CC BY-NC 4.0。 | 未執行，需確認範例與權重用途並完成舊版環境及雜湊鎖定；官方流程測的是經前處理的 FloorPlanCAD，原始 DWG 需獨立映射。 |
| CubiCasa5K | 固定 commit、Zenodo 記錄見 registry。上游為 CC BY-NC 4.0，商用候選停用。官方環境 Python 3.6.5、PyTorch 1.0、CUDA 9、OpenCV 3.1，可選 NVIDIA Docker，LMDB 需約 105 GB。 | 未下載或執行。官方範例為點陣平面圖及標註，另需確認權重用途及測試對照。 |

鎖定版本、官方網址與安裝狀態見 registry.json，輸入來源及雜湊見 fixtures.json。測試樣本用於本機查核，交付包不附上游原始 CAD、IES 或引擎二進位。

## Radiance 測點

燈具中心位於原點，測點法向 +Z。使用 rtrace -I+ -ab 0 -dj 0，依 179 × (0.265R + 0.670G + 0.065B) 換算 lux。三點距中心 5、10、20 m，結果約 31.2974、7.8539、1.9547 lx。兩段距離倍率檢查採近似平方反比，用來偵測尺度和方向錯誤。此數據為真實光度輸入的獨立運算，工程比對需另有實際房間、燈位、配光方向、表面反射、工作面與參考值。

## DIALux Benchmark 及後續串接條件

先固定實案 DWG/DXF、同一份 IES 和 DIALux evo 專案及逐點匯出。登錄輸入 SHA-256、DIALux 版本、場景單位與原點、燈具姿態、光通量倍率、維護係數、材質反射率，以及每個測點的 ID、XYZ、法向與有效範圍。對照前固定可接受的座標誤差、逐點及區域誤差門檻。以 ID 為主比對並驗證座標和法向，缺漏或重複即中止。報告逐點差、偏差、MAE、RMSE、最大誤差、平均／最小照度和均勻度，並附原始輸出、命令和版本。DIALux 結果作交叉比對基準；如需驗證現場照度則另採已校正量測。

第一個實案需具備可核准的圖面單位、樓層高度、開口、燈具配光檔與燈位，以及同案的參考測點。後續 Adapter 和共用 Schema 的驗證應保留 DXF 實體 handle、來源檔雜湊、原始單位及 WCS→場景轉換，統一右手系 Z 向上、長度 m、照度 lx。穩定的空間及測點 ID 應可追溯到來源。AI 候選附模型、版本和信心值，工程用幾何須通過人工或可重現的規則驗證。取得實案測試結果之後再定案 Spatial Core。

主要資料來源：[Radiance 授權](https://raw.githubusercontent.com/LBNL-ETA/Radiance/rad6R0P3/License.txt) · [GNU LibreDWG](https://www.gnu.org/software/libredwg/) · [Blender LTS](https://www.blender.org/download/LTS/) · [FloorPlanCAD 授權](https://floorplancad.github.io/#license) · [CubiCasa5K 授權](https://github.com/CubiCasa/CubiCasa5k/blob/c34440266665a11f4484eb06cd2e4b7d72ad76c1/LICENSE)

## 測試紀錄

驗證官方下載及 SHA-256 後，七項獨立測試全數通過。第一次測試中，Shapely 已完成面積與殘線斷言，但 Windows CP950 無法輸出平方公尺字元，導致測試程序回報錯誤。修正輸出字元並重跑，幾何判準保持原樣。直接 pip 連線失敗，實際採用 PyPI 官方 wheel 並逐一核對 lock 中的 SHA-256。Git clone 首次遇到 Windows SChannel 憑證錯誤，改以 Git 的 OpenSSL 後端重新檢出。
