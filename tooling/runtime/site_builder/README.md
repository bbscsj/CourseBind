# 課程網站建置 / Course site builder

在獨立課程根目錄執行 `python coursebind.py build`，再以 `python coursebind.py verify` 核對輸出。來源檔案與摘要存在各版本的 build_manifest.json。編輯 Markdown 後重新建置，避免直接修改 HTML。

From a standalone course root, run `python coursebind.py build`, then `python coursebind.py verify`. Each edition records its sources and hashes in build_manifest.json. Edit Markdown and rebuild rather than editing HTML.

- site/student 只輸出課綱列出的學員教材、練習資料與題目。<br>
  site/student contains only the student materials, exercise data and questions listed in the curriculum.
- site/instructor 包含講師版內容、解答與簡報，應限制存取。<br>
  Restrict access to site/instructor because it contains teaching materials, answers and slides.

實際清單由 course.json 和 defaults/ 生成。交付前逐頁檢查，勿將整個 site 目錄當成學員版。

The generator derives file lists from course.json and defaults/. Check every page before distribution. Keep the complete site folder separate from the student package.
