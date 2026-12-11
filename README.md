# 香港天氣自動紀錄網頁（Hong Kong Weather Tracker）

全自動抓取並紀錄香港指定座標（預設：**錦田 `22.44°N, 114.06°E`**）嘅即時氣溫、相對濕度與 WMO 天氣代碼，透過 GitHub Actions 每 12 小時自動更新 `data.json`，並以 GitHub Pages 即時展示最新天氣及歷史走勢圖表。

## 專案架構

- `fetch_weather.py`：使用 Python 標準函式庫（無需安裝額外套件）向 [Open-Meteo API](https://open-meteo.com/) 抓取最新氣溫、濕度與天氣代碼，並連同香港時間（`Asia/Hong_Kong`）時間戳記追加寫入 `data.json`。
- `data.json`：儲存地點資訊與所有歷史天氣紀錄。
- `.github/workflows/update-weather.yml`：GitHub Actions 自動排程，每日 **香港時間 08:00（00:00 UTC）及 20:00（12:00 UTC）** 自動執行並推送更新，亦支援於 GitHub Actions 頁面手動觸發（`workflow_dispatch`）。
- `index.html`：響應式天氣紀錄儀表板，讀取 `data.json` 並顯示最新天氣卡片、統計摘要、溫度／濕度雙軸互動圖表、歷史明細表格及 CSV 匯出功能。

## 自訂監測地點（經緯度）

如要更改監測地點，只需編輯 `.github/workflows/update-weather.yml` 頂部嘅 `env` 變數：

```yaml
env:
  WEATHER_LAT: "22.44"
  WEATHER_LON: "114.06"
  WEATHER_LOCATION: "錦田（香港）"
```

亦可以喺本機直接以參數測試：

```bash
python3 fetch_weather.py --lat 22.30 --lon 114.17 --location "尖沙咀（香港）"
```

## 更換自訂介面

如果你想換入自己編寫嘅 `index.html`，只需直接覆蓋專案根目錄嘅 `index.html` 並推送到 `main` 分支，GitHub Pages 會自動重新部署。
