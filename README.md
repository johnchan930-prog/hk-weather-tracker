# 香港氣象監測站（Hong Kong Weather Tracker）

全自動抓取並紀錄香港指定座標（預設：**新界 • 錦田監測點 `22.44°N, 114.06°E`**）嘅氣溫、體感溫度、相對濕度與 WMO 天氣代碼，透過 GitHub Actions 每 12 小時自動更新 `data.json`，並以 GitHub Pages 部署你設計嘅即時天氣監測與溫差對比儀表板。

## 專案檔案

- `fetch_weather.py`：使用 Python 標準函式庫（零外部依賴）呼叫 [Open-Meteo API](https://open-meteo.com/)，抓取最新氣溫（`temperature_2m`）、體感溫度（`apparent_temperature`）、相對濕度（`relative_humidity_2m`）與天氣代碼（`weather_code`），並連同香港時間（`Asia/Hong_Kong`）時間戳記追加寫入 `data.json`。
- `data.json`：儲存監測點座標與所有每 12 小時歸檔歷史紀錄。
- `.github/workflows/update-weather.yml`：GitHub Actions 自動排程，每日 **香港時間 08:00（00:00 UTC）及 20:00（12:00 UTC）** 自動執行並推送最新 `data.json`，亦支援手動觸發（`workflow_dispatch`）。
- `index.html`：已串接 `data.json` 嘅即時天氣監測與溫差對比儀表板，支援：
  - 即時天氣卡片（氣溫、體感溫度、相對濕度、早晚溫差、WMO 天氣圖示）
  - 每日早（08:00）／晚（20:00）實際氣溫與體感溫度雙折線圖
  - 歷史數據表格（自動計算與前 12 小時溫差）
  - 手動刷新（重新載入 `data.json` 並即時向 Open-Meteo 同步最新實況）

## 更改監測點經緯度

編輯 `.github/workflows/update-weather.yml` 頂部嘅 `env` 設定即可：

```yaml
env:
  WEATHER_LAT: "22.44"
  WEATHER_LON: "114.06"
  WEATHER_LOCATION: "新界 • 錦田監測點"
```

本機測試指令：

```bash
python3 fetch_weather.py --lat 22.44 --lon 114.06 --location "新界 • 錦田監測點"
```
