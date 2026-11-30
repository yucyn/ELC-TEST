# ELC Spatial Core 1.0 架構與 Phase 1 允收規格

## 車庫照度回歸門檻

以下為 **bishop-overland-garage-v1** 的暫定回歸門檻，固定九個測點、同一 IES、場景及參考檔。差值採 Radiance − DIALux。所有列都須通過。

| 指標 | 目前結果 | 門檻 |
| --- | ---: | ---: |
| 平均偏差絕對值 | 0.36 lx | ≤ 1.5 lx |
| MAE | 1.14 lx | ≤ 2.5 lx |
| RMSE | 1.44 lx | ≤ 3.0 lx |
| 每一點絕對差 | 最大 3.50 lx，P22 | ≤ min(8 lx, max(3 lx, 參考值 × 3%)) |
| 對位 | 9/9，最大座標差約 0.0006 mm | 各 ID 唯一、XYZ 距離 ≤ 1 mm、單位法向向量差 ≤ 10⁻⁶ |

門檻是基於這個案例事後提出並固定的工程回歸預算。DIALux 值圖以 1 lx 顯示，若採最近整數四捨五入，量化差上限約 0.5 lx。保持同一個 Radiance 八叉樹與測點，提高環境取樣後，對已發布結果的最大單點變動是 0.40 lx，重跑的整體最差偏差絕對值、MAE、RMSE 分別為 0.62、1.35、1.54 lx。把 0.5 lx 參考輸出量化預算加到這組上緣，再向上保留工程餘裕，得到 1.5、2.5、3.0 lx 的三道整體門檻。這是容限配置，樣本不足以估計統計置信區間。逐點容限使本案 26–67 lx 的點限於 3 lx，502 lx 的中心點限於 8 lx，兼顧暗部的量化誤差及亮部的局部偏差。

相同門檻目前僅適用本車庫案例。資料擴充採 CIE 171 公開方法描述的分項驗證路徑，先比對直接光解析解，再驗證漫反射、非對稱配光與遮蔽，最後用有量測不確定度的校正儀器實測場景。每案獨立凍結參考資料、規格與門檻。跨引擎數值一致性的通過紀錄適用軟體回歸，照明規範及現場驗收須有各自的判據與證據。 [CIE 171:2006](https://www.cie.co.at/publications/test-cases-assess-accuracy-lighting-computer-programs) · [Radiance rtrace 取樣參數](https://www.radiance-online.org/learning/documentation/manual-pages/pdfs/rtrace.pdf)

## 架構與共用 Schema

Spatial Core 是獨立的計算工作層。既有 ELC 以工作 ID 取得狀態與報告連結，Lab 工作者以 CLI／佇列執行，現階段的入口為本機 CLI。模型是版本化 JSON 與內容雜湊附件。

```mermaid
flowchart LR
    CAD["DWG / DXF"] --> Ingest["LibreDWG / ezdxf"]
    Ingest --> Geo["Shapely 拓樸與幾何檢查"]
    Ingest --> AI["辨識候選"]
    AI --> Review["人工或規則驗證"]
    Geo --> Review
    Review --> Scene["Spatial Core Scene 1.0"]
    IES["原廠 IES"] --> Scene
    Scene --> Blender["Blender 模型"]
    Scene --> Rad["Radiance 照度"]
    Dialux["DIALux 固定參考"] --> Bench["逐點 Benchmark"]
    Rad --> Bench
    Bench --> Report["工程報告及溯源清單"]
```

- **場景座標**採右手系、Z 向上，長度 m、角度 deg、照度 lx。保留 CAD WCS、原始單位判讀與仿射矩陣。矩陣為 row-major，乘上齊次欄向量。燈具位置是 IES 配光中心，四元數依 wxyz 排列，將局部座標旋轉到世界座標，局部光軸為 −Z。照度點的法向需為單位向量。
- **空間、表面、材料、燈具與工作面**由獨立 ID 連結。表面記錄朝室內的有向頂點，材料存 0–1 漫反射率。空間／圖元 ID 綁定已登錄的來源識別與圖元 handle；合成物件記錄來源關聯和規則版本。測點 ID 綁定測點集，改點座標或取樣配置須發布新版。新增材質模型或開口語意前須定義跨引擎映射與案例。
- **結構與語意檢查**分兩階段。JSON Schema 檢查型別、範圍與必填欄位。編譯場景前檢查全域 ID、所有引用、矩陣和四元數、封閉性與繞序、測點是否在域內及其法向。測試範例已通過 Draft 2020-12 結構驗證，Windows Worker 另執行已實作的封閉凸室語意驗證。
- **AI 辨識**以候選附件進入，保存模型／權重雜湊、前處理、輸入圖元、類別、分數及版本。確認後由審查記錄產生新場景版本，承接候選、接受理由與驗證者。候選及未確認授權的依賴無法進入工程計算 Worker。

## Adapter 與資料溯源

`adapter.py` 定義統一的型別介面。每個 Adapter 登記引擎 ID、固定版本、能力、授權、安裝雜湊、支援的 Schema 版本以及自我測試。傳入 run ID、已驗證的場景、角色具名的輸入附件、參數與工作目錄，回傳狀態、附件、執行清單及診斷。每個工作目錄使用獨立暫存區、設定超時，成功後原子發布附件清單。相同輸入雜湊、引擎版本和參數才可重用快取。暫存輸出及缺少證據的結果不得被標記為成功。

| 能力 | 實作邊界 |
| --- | --- |
| convert_cad / parse_cad | DWG 先經 LibreDWG CLI，保存原檔及衍生 DXF 雜湊、警告及資料損失。ezdxf 提供原始圖元 ID、層、座標，Shapely 驗證拓樸。 |
| recognize | AI 外部程序接收已審查格式，輸出候選與模型證據。 |
| build_model | Blender 背景程序由同一份 Scene 輸出 .blend，回報幾何、單位及物件 ID。 |
| simulate_lighting | Radiance CLI 由同一份 Scene 產生模型、IES 轉檔、測點 RGB、lux CSV 及警告。 |
| import_reference | 讀取已凍結 DIALux .evo 與原始 DXF 值圖，保留人工抄錄清單與 DXF 點 ID，執行對位檢查。 |

原始 CAD、轉換檔、IES、規則、模型、場景、數值結果及報告都保存各自的 SHA-256。執行清單至少記錄 run ID、階段、上游 run ID、引擎版本與二進位雜湊、程式 commit、精確命令與參數、輸入輸出雜湊、開始／結束時間、exit code 和警告。每一層使用附件角色和可追溯 ID 回填到場景。照度 CSV 需掛回 scene hash、measurement_set_id、IES hash 與 run ID，避免將其他專案或錯誤版本的結果代入。

## 自動化 Benchmark

目前已具備可重跑的車庫閘門。鎖定 profile、原始 DIALux DXF、轉寫清單、場景與參考 CSV。用既有 candidate.py 從同一份場景和 IES 重跑 Blender／Radiance，再以實算 CSV 進閘門。閘門對照場景及 DIALux CSV 的雜湊，檢查點數、ID、XYZ、法向及數值，輸出逐項判定。exit code 0 為通過、1 為超限、2 為輸入無效。DIALux 的版本或設定變更時，由操作者重算及保存原生證據，經審查後另發 profile。例行回歸重跑 Radiance，使用固定且經審查的 DIALux 參考。

```text
python benchmark/candidate.py scene-v0.1.json panel.ies engines new-run
python benchmark/gate.py benchmark/garage-profile.json scene-v0.1.json dialux.csv new-run/radiance.csv
```

CI 建議分為快、慢兩層。每次提交先跑結構、座標與閘門的拒絕路徑。引擎或參數變更時，在有固定版二進位的 Windows Worker 上跑正式端到端，保存原生證據及 run manifest；計算、比對與發佈報告採相同的命令列路徑。新增案例依序涵蓋解析直接光、控制反射、非對稱 IES 的旋轉、遮蔽，以及實測資料。

現行 Windows 車庫入口已接上 Spatial Core 1.0。執行 run_garage.py 時，從原始雜湊鎖定的 v0.1 場景遷移，套用人工審查過的來源映射，再以 1.0 場景驗證及執行。Worker 目前支援單一凸形封閉空間、單一向下燈具與純電光，維護係數及光輸出倍率固定為 1；其他條件會明確拒絕。Benchmark 應由 GitHub Actions 的 workflow_dispatch 以核准的原廠 IES 執行，避免將原始 IES 隨程式碼發布。

### Windows 執行入口

在儲存庫根目錄執行 PowerShell。下例假設原始 DXF 與 IES 已由授權來源放入 benchmark-inputs，並使用已鎖定的 CPython 3.13 x64。

```powershell
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
$env:PYTHONPATH = 'integration-lab/benchmark;integration-lab/spatial-core'
& $python -m pip install --only-binary=:all: --require-hashes -r integration-lab/requirements-win-cp313.lock -r integration-lab/spatial-core/schema-deps-win-cp313.lock
& $python integration-lab/bootstrap.py --engines engines
& $python -X utf8 -m unittest discover -s integration-lab/spatial-core -p 'test_*.py' -v
& $python -X utf8 integration-lab/spatial-core/run_garage.py --cad benchmark-inputs/garage.dxf --ies benchmark-inputs/panel.ies --engines engines --out benchmark-run
```

Windows CI 的 checks 工作會在提交和 PR 觸發，含固定場景遷移、幾何、來源及參考資料拒絕測試。完整引擎工作採手動觸發，使用 GitHub Actions 的 ELC_GARAGE_IES_BASE64 secret 供應原始 IES 位元組的 Base64。CI 會比對 SHA-256，日期不同的原廠重新下載檔需要另行核對，無法取代已凍結輸入。工作流程尚待推送、設定該 secret 及首次 GitHub-hosted 執行。

Benchmark 保留鎖定 v0.1 及 DIALux CSV 作對照，轉遷生產運算使用輸出的 1.0 scene.json。run.json 連結兩代場景、來源值圖、執行檔／命令清單、程式雜湊與判定。程式執行失敗時發布 failure.json 及已寫出的診斷檔；閘門超限時仍保留實際數值及逐點判定。

來源：[GitHub Actions secrets](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions) · [actions/checkout](https://github.com/actions/checkout/tree/v4) · [actions/setup-python](https://github.com/actions/setup-python/tree/v5) · [actions/upload-artifact](https://github.com/actions/upload-artifact/tree/v4)
