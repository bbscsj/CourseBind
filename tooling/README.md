# CourseBind 工具 · Tools

建立課程時，系統依 tooling/bundle.json 複製網頁建置器、Markdown 轉換器、預設設定及簡報模板。使用 Python 3.12 以上與 pyproject.toml 列出的套件。編輯本機教材後執行 python coursebind.py check，再建置網站。Mermaid 圖表需要 Playwright Chromium。第三方元件見 NOTICE.md。

When creating a course, CourseBind copies the site builder, Markdown renderer, default settings and slide template listed in tooling/bundle.json. Use Python 3.12 or later and install the packages listed in pyproject.toml. After editing, run `python coursebind.py check` before building. Mermaid diagrams require Playwright Chromium. See NOTICE.md for third-party components.

在開發工作區，runtime/ 放置可分發工具，tests/ 放置整合測試。維護者修改工具或範本後，先審查檔案清單及內容，再執行 python tooling/manifest.py 更新既有項目的摘要。新增或移除檔案須先手動調整清單。最後執行 python coursebind.py baseline 和 python coursebind.py test。

In the development workspace, tooling/runtime/ holds distributable tools and tooling/tests/ contains integration tests. After changing tools or templates, review the manifest and file contents. Manually update the file list for additions or removals, then run `python tooling/manifest.py` to refresh hashes. Finish with `python coursebind.py baseline` and `python coursebind.py test`.
