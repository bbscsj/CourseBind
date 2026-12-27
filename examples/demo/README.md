# 示範網站 · Demo

在專案根目錄安裝 README 列出的套件，再執行以下命令。產生網站不需 API 金鑰，擷取截圖需要 Playwright Chromium。

Install the README dependencies at the project root and run the commands below. Building needs no API key. Screenshots require Playwright Chromium.

```sh
python examples/demo/build.py
python -m playwright install chromium
python examples/demo/screenshots.py
```

開啟 dist/demo/index.html。生成器只讀取 examples/GAI 中的示範需求與教材，使用暫存目錄建立新課，再執行 sync、check、slides、build、verify 及 preflight。評量政策和治理文件保留待審，因此 preflight 會阻擋正式授證。明細收錄於完整課程的 VALIDATION.md。此工具不會核准課程。

Open dist/demo/index.html. The builder reads the sample brief and course from examples/GAI. It creates a clean course in a temporary directory, then runs sync, check, slides, build, verify and preflight. Assessment and governance documents await review, so preflight blocks certification. See VALIDATION.md in the full course. Building never grants approval.

預設目的地須不存在。重建可先移走舊目錄或用 `python examples/demo/build.py --out dist/preview2`。截圖工具固定讀取 dist/demo，更新 docs/screenshots 的五張網頁圖片。只將示範輸入、模板、建置腳本及截圖納入版控。

Start with an unused output path. Move the previous build or run `python examples/demo/build.py --out dist/preview2`. The screenshot tool always reads dist/demo and updates five web previews in docs/screenshots. Track inputs, templates, build scripts and previews only.

| 下載檔 / Download | 解壓後入口 / Open after extraction | 適用對象 / Audience |
|---|---|---|
| CourseBind-Demo.zip | index.html | 想瀏覽完整展示的使用者，含解答<br>Full demo with answers |
| CourseBind-GAI-Student.zip | student/index.html | 學員，不含簡報和講師檔案<br>Students. No slide decks or instructor files. |
| CourseBind-GAI-Slides.zip | 六份以模組代號命名的 PPTX / Six decks named by module ID | 講師，含解答<br>Instructors. Includes notes and answers. |
| CourseBind-GAI-Course.zip | GAI/README.md、GAI/course.json | 教材編輯者，含解答與獨立工具<br>Editors. Includes answers and standalone tools. |

## 自動建置與發布 / GitHub Actions

[工作流程](../../.github/workflows/demo.yml) 在推送 main、版本標籤、Pull Request 或手動執行時建置、跑測試、擷取預覽圖，並將示範 ZIP 和截圖保存在該次執行的 Artifacts。README 使用經審閱後提交的截圖。工作流程不會自動提交或更新 README。

The [workflow](../../.github/workflows/demo.yml) runs on pushes to main, version tags, pull requests and manual dispatch. It builds the demo, runs tests and captures screenshots. Find the ZIPs and images under Artifacts for that run. Review and commit README screenshots manually.

兩個發布動作預設關閉。使用公開合成教材，完整示範會公開講師解答，勿代入真實課程或學員資料。

Both publishing options default to off. The full demo exposes answer keys. Use public synthetic data only. Never include real courses or student records.

- **Pages**　在 Settings → Pages 選 GitHub Actions。到 Actions → CourseBind demo → Run workflow，選 main 並勾選 pages。部署 dist/demo，不部署原始碼工作區。<br>
  **Pages**  Select GitHub Actions under Settings → Pages. Under Actions → CourseBind demo → Run workflow, select main and enable pages. Only dist/demo is deployed.
- **Release**　先建立含此工作流程的 v 開頭標籤及對應 Release。手動執行時選該標籤，勾選 release。附加四個 ZIP，若同名檔案已存在會停止。此工作不建立 Release，也不覆寫資產。<br>
  **Release**  Create a v-prefixed tag containing this workflow and a matching release. Select that tag on manual dispatch and enable release to attach four ZIPs. The job stops on a filename conflict. It neither creates a release nor overwrites assets.

[GitHub Pages 工作流程說明 / Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

簡報預覽取自 GAI-101 的封面和第四頁。更新 templates/Presentation.pptx 後，請重新生成示範、核對投影片，再更新 slides.png 和 lesson.png。

Slide previews use the cover and fourth slide of GAI-101. After editing templates/Presentation.pptx, rebuild the sample, inspect the slides and update slides.png and lesson.png.
