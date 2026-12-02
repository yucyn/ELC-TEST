# Phase 1 車庫雙燈驗證

本機 Windows 上的 DIALux evo 13.0 與 Radiance 雙燈比對，十點及三項彙總門檻全數通過。差值定義為 Radiance 減 DIALux，單位為 lx。

## DIALux 校正

新增右燈時帶入維護係數 0.80，左燈為 1.00。將右燈改為 1.00 後，原中排 P21 和 P23 由 269 與 223 lx 改為 274 與 273 lx。Light scene 1 顯示同一燈群含兩盞燈，輸出 100%，無日光。兩盞 Philips 911401800287 燈具均為零旋轉，世界座標的配光中心分別為 (2.2258, 3.1750, 2.6500) m 與 (4.2258, 3.1750, 2.6500) m。DIALux 定位高度為 2.750 m，工作面上方配光中心高度為 1.850 m。

九個網格點沿用 Calculation surface 1，另取 P24 的水平照度。DXF 值圖以整數 lx 轉錄，並以 DLX_CALC 的點標記 handle 與座標核對。預設 Working plane 排除於比對。

## 十點照度

| 測點 | DIALux | Radiance | 差值 | 絕對差上限 | 判定 |
| --- | ---: | ---: | ---: | ---: | --- |
| P11 | 64 | 62.256 | -1.744 | 3.00 | 通過 |
| P12 | 103 | 100.646 | -2.354 | 3.00 | 通過 |
| P13 | 64 | 62.237 | -1.763 | 3.00 | 通過 |
| P21 | 274 | 273.587 | -0.413 | 5.48 | 通過 |
| P22 | 586 | 587.356 | +1.356 | 8.00 | 通過 |
| P23 | 273 | 273.649 | +0.649 | 5.46 | 通過 |
| P31 | 64 | 62.443 | -1.557 | 3.00 | 通過 |
| P32 | 103 | 100.677 | -2.323 | 3.00 | 通過 |
| P33 | 64 | 62.112 | -1.888 | 3.00 | 通過 |
| P24 | 589 | 590.466 | +1.466 | 8.00 | 通過 |

雙燈平均偏差 -0.857 lx、MAE 1.551 lx、RMSE 1.663 lx。單燈原基準重跑 9／9 通過，平均偏差 -0.400 lx、MAE 1.152 lx、RMSE 1.431 lx。單燈參考、場景與門檻沿用原鎖檔。單元測試 6 項通過，已重新開啟 Blender 檔確認 L01 與 L02 座標。

## 重現及追溯

從儲存庫根目錄沿用 Phase 1 的 Windows Python 依賴與便攜引擎，設定 `PYTHONPATH=integration-lab/benchmark;integration-lab/spatial-core`，執行 `python integration-lab/spatial-core/run_garage.py --cad benchmark-inputs/garage.dxf --ies benchmark-inputs/panel.ies --engines engines --out dual-run --dual`。拿掉 `--dual` 並指定新的輸出目錄即可重跑單燈。

- 事前規格 SHA-256 `0318e6fc70527b1d8a2656c8f164b00aa2e7f3f6f07ad0ffaa40dbebb821a196`
- DIALux EVO SHA-256 `58f8134cf8c983f8bcc226eab79fa12364f3e81ab305df33c5b344410eda1cbb`
- DIALux DXF SHA-256 `4fdfd24b5d5a271019af9d7093c0135ac00398e3272c89052fb276d385b6b495`
- DIALux CSV SHA-256 `771f7db6d7fb218762dece2feedbf6960803c37d1d9a8dd4230771cc338b1d2f`
- 原廠 IES SHA-256 `7d957b2be42834714567e69d029586c03bc39cfc10768937455170259b2d012c`

本次涵蓋封閉凸室、兩盞共用同一 IES 的向下燈具及純電光。Radiance 的 ies2rad 回報未指定燈色類型並使用預設。這是跨引擎回歸驗證，現場照度未量測。

## Windows CI

Spatial Core Windows 的 verified-engines 矩陣獨立執行單燈與雙燈。單燈保留原九點驗收及 spatial-core-garage 產物名稱；雙燈輸出 spatial-core-garage-dual。兩案均使用原有 IES secret，鎖定的參考檔位於 locked 目錄。原廠 IES 及包含配光資料的 EVO 專案留在本機。

[事前允收規格](garage-dual-acceptance.md) · [雙燈鎖定設定](garage-dual-profile.json) · [DIALux 十點基準](locked/dialux-dual.csv)
