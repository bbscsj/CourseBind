# 離線 Markdown 轉換器 / Offline Markdown renderer

在已建立的課程中執行 `python coursebind.py preview README.md`。HTML 寫入 site/preview。只轉換受信任、經審閱的本機素材。完整課程網站由 [site_builder](../site_builder/README.md) 處理。

In a generated course, run `python coursebind.py preview README.md`. The HTML goes to site/preview. Use trusted, reviewed local inputs only. See [site_builder](../site_builder/README.md) for the whole course.

Mermaid 圖表在建置時使用內附 JavaScript 和 Playwright Chromium 產生 SVG。安裝指令為 `python -m playwright install chromium`。若使用本機瀏覽器，可設定 CHROMIUM_PATH。閱讀產出的 HTML 不需執行圖表引擎。

At build time, Mermaid uses bundled JavaScript and Playwright Chromium to generate SVG. Run `python -m playwright install chromium` or set CHROMIUM_PATH for an installed browser. Readers do not need a diagram engine.
