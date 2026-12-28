# CourseBind 2.0.0 驗證 · Validation

在 macOS、Python 3.12.9 的獨立虛擬環境中，依 pyproject.toml 安裝 Mistune 3.4.0 與 Playwright 1.66.1，使用本機 Chromium。

Tested on macOS with Python 3.12.9 in an isolated virtual environment using Mistune 3.4.0 and Playwright 1.66.1 from pyproject.toml and a local Chromium installation.

| 檢查 / Check | 結果 / Result |
|---|---|
| python coursebind.py baseline | 27 份內附工具及範本符合摘要<br>All 27 bundled tools and templates matched their recorded hashes. |
| python coursebind.py test | 50 項課程及封裝、1 項瀏覽器整合、25 項轉換器及網站測試通過<br>50 course and packaging tests, one browser integration test and 25 renderer and site tests passed. |
| 合成範例 / OPS sample | 2 份簡報、學員與講師網站均可在本機產生及核對<br>Generated and checked two decks and both site editions locally. |

測試涵蓋跨工作階段接續、課綱不符、手工修改衝突、未列入清單的檔案、答案分版、站內連結、圖表渲染及過期輸出。範例刻意保留核准欄位空白，preflight 應阻止正式發行。

The suite covers draft handoff, plan mismatches, manual edits, unlisted files, answer separation, internal links, diagram rendering and stale output. The sample leaves approvals blank so preflight blocks release.

未驗證 Windows 或實際 AI 客戶端對話。自動測試不能替代內容審閱、權利確認或正式課程核准。

Windows and live AI client sessions were not tested. Automated checks do not replace editorial review, rights clearance or formal course approval.

## GAI 展示課程 · GAI demo

- 6 個模組、12 小時、30 組問答、6 份簡報共 36 頁。學員版 34 頁、講師版 92 頁。含展示首頁共驗證 937 個站內連結。<br>
  Six modules, 12 hours, 30 question–answer pairs and 36 slides across six decks. The 34 student pages, 92 instructor pages and landing page passed 937 internal link checks.
- 在 Chromium 以 390 和 1280 像素寬度檢查展示首頁及第一課兩版頁面。README 截圖來自實際建置結果。<br>
  Checked the landing page and both first-lesson views in Chromium at 390 and 1280 pixels. README screenshots show the actual build.
- 解壓完整課程後重新執行 verify 通過。學員版未找到 30 題解答及 6 份實作預期結果的完整字串。此比對無法辨識部分答案或改寫。<br>
  The extracted course passed verify. The student edition contained none of the 30 complete answer strings or six full exercise solutions. This comparison may miss fragments and paraphrases.
- preflight 保留 16 項待審事項。示範課程僅供練習。<br>
  Preflight lists 16 blockers. The sample course is for practice only.

## 教材與簡報樣式 · Course and slide design

重建示範後，127 頁 HTML 在 390 與 1280 像素寬度均未出現整頁橫向溢出。測試目錄開關與五種網頁預覽。使用本機渲染器查看六份簡報，核對 36 頁的文字與講師備註。簡報主題圖置於兩個版面的背景，文字仍為可編輯的欄位。未使用 Microsoft PowerPoint 原生程式驗證。

None of the 127 HTML pages overflowed horizontally at 390 or 1280 pixels. Checked the contents toggle and five web previews. Locally rendered all six decks and checked slide text and speaker notes across 36 slides. Both layouts use background artwork and editable text. Native Microsoft PowerPoint was not tested.

## 2.0 閱讀課程 · Reading course

以天氣紀錄範例驗證雙版網站及 PPTX 匯出。

Verified both sites and PPTX export with the weather course.

WX-101 共 8 頁，最後兩頁的解答放在講師備註。因本機 LibreOffice 缺少中文字型，另用其他渲染器檢視版面。尚未在 PowerPoint 中測試。

WX-101 has eight slides. Answers for the final two questions appear in speaker notes. Local LibreOffice lacked Chinese fonts, so we checked the layout with another renderer. Native PowerPoint testing is pending.

## Python 套件 · Python package

從原始碼發行包建置 wheel，在全新虛擬環境安裝後於專案外執行。核對套件內 58 個檔案及 27 項基準摘要。內附入門課程和自訂天氣課程均通過 PPTX、學員版與講師版網站建置及驗證。另以獨立課程的 coursebind.py 複驗。

Built the wheel from the source distribution, installed it into a fresh virtual environment and ran it outside the checkout. Verified 58 package files and 27 baseline hashes. The bundled starter and custom weather course both passed PPTX generation and both website builds and checks. Also checked the standalone coursebind.py entry point.

## 離線作者指南 · Offline Authoring guide

2026-12-28 · CourseBind 2.0.2 · macOS · Python 3.12.9

| 範圍 / Scope | 複核結果 / Verified result |
| --- | --- |
| 來源與測試 / Sources and tests | `python tooling/build_authoring.py` 重建 HTML；檢查 Markdown、產生器與互動腳本一致。基線 27 項，完整測試 77 項（51 課程及封裝、1 瀏覽器整合、25 轉換與網站）通過。 / Regenerated the HTML and checked it against the Markdown, generator and embedded script. All 27 baseline hashes and 77 tests passed (51 course and packaging, 1 browser integration and 25 converter and site tests). |
| 套件與課程 / Package and course | 從 sdist 建置 wheel，兩者通過 `twine check`。由安裝版 CLI 在無可用 Playwright 瀏覽器的環境建立獨立課程，依序執行 `sync`、`check`、`slides`、`build`、`verify`；`preflight` 如預期因時數待核准而阻止交付。 / Built the wheel from the sdist; both passed `twine check`. From the installed CLI, created the course without an available Playwright browser and ran `sync`, `check`, `slides`, `build` and `verify`. `preflight` blocked release as expected because hours are pending. |
| 分版 / Edition separation | 雨量 CSV 出現在兩版；授課備註僅在講師版；作者指南不進入兩版分發網站。四份外部 Markdown 的自訂範例及內嵌補充模式亦曾實測通過。 / Both editions contain the rainfall CSV, only the instructor edition contains notes, and neither site contains the authoring guide. The four-file custom Markdown example and inline extension also passed earlier checks. |
| 離線體驗 / Offline experience | 來源工作區與獨立課程均以離線 Chromium 核對手冊連結、欄位標籤、附件與自訂文件節點、兩張內嵌 SVG，以及停用 JavaScript 的備用說明。390 與 1280 像素寬度無整頁橫向溢出；未發出 HTTP 請求。 / Offline Chromium verified links, requirement badges, asset and document nodes, two inline SVG diagrams and the no-JavaScript fallback. No page-level horizontal overflow at 390 or 1280 pixels and no HTTP requests. |

未發布；未在其他瀏覽器或 Markdown 預覽器驗證，也未執行人工逐頁審查。 / Nothing was published. Other browsers, Markdown previewers and manual page-by-page review were not tested.

## v2.0.3 發行前驗證 · v2.0.3 release checks

2026-12-28 · macOS · Python 3.12.9。27 項基線及 77 項完整測試通過。由 sdist 建置 wheel，兩個套件通過 `twine check`；確認檔名及安裝後的 CLI 版本均為 2.0.3、套件內含離線指南及範例附件，並成功建置合成示範。此處記錄的是本機發行前檢查。

2026-12-28 · macOS · Python 3.12.9. All 27 baseline hashes and 77 tests passed. Built the wheel from the sdist and passed `twine check` for both. Verified matching 2.0.3 package filenames and installed CLI version, bundled offline guide and sample attachments, and a successful synthetic demo build. These are local pre-release checks.
