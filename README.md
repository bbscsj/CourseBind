# CourseBind

[![CI](https://github.com/bbscsj/CourseBind/actions/workflows/ci.yml/badge.svg)](https://github.com/bbscsj/CourseBind/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/bbscsj/CourseBind)](https://github.com/bbscsj/CourseBind/releases) [![MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**AI 輔助課程編寫與發布工具 / AI-Assisted Course Authoring & Publishing Toolkit** · v2.0.3 · [MIT](LICENSE)

一份來源，多種教材。 / One source. Multiple learning resources.

把一份中英雙語課程資料轉成講師指南、學員手冊、練習、題庫、PowerPoint 與可離線閱讀的兩版網站。可以直接編輯 JSON，也能用 VS Code Copilot 或 Codex 從主題開始編寫。

CourseBind turns one bilingual course file into instructor guides, student handbooks, exercises, question banks, PowerPoint slides and two offline websites. Edit JSON directly or start with a topic in VS Code Copilot or Codex.

[入門手冊 / Quick start](docs/Start_Here.html) · [AI 編寫與續作 / AI authoring](docs/AI_Authoring.md) · 作者指南 / Authoring guide：[離線 HTML / Offline HTML](docs/Authoring.html) · [Markdown](docs/Authoring.md) · [課程規格 / Course standard](docs/CourseBind_Standard.md)

[GitHub 發行流程 / GitHub release process](docs/Releasing.md)

## 安裝命令列工具 · Install the CLI

在 Python 3.12 以上的虛擬環境中，從原始碼根目錄執行 `python -m pip install .`，或用 `python -m pip install /path/to/coursebind-2.0.3-py3-none-any.whl` 安裝本機 wheel。安裝後可在任意可寫入的資料夾執行下列指令。

In a Python 3.12+ virtual environment, run `python -m pip install .` from the source root or install a local wheel with `python -m pip install /path/to/coursebind-2.0.3-py3-none-any.whl`. Run the following in any writable directory.

```sh
coursebind baseline
coursebind create MyCourse
cd MyCourse
coursebind sync
coursebind check
coursebind export pptx
coursebind build
coursebind verify
```

省略 JSON 時會使用內附範例。自訂課程請用 `coursebind create my-course.json MyCourse`。建置時請在課程根目錄執行。可用 `python -m coursebind` 代替 `coursebind`。獨立課程保留 `python coursebind.py` 入口。使用 Mermaid 時另執行 `python -m playwright install chromium`。

Omit the JSON to use the bundled starter, or run `coursebind create my-course.json MyCourse` for your own course. Run build commands from the generated course root. You can use `python -m coursebind` in place of `coursebind`. Standalone courses retain `python coursebind.py`. For Mermaid diagrams, also run `python -m playwright install chromium`.

## 2.0 多語課程 · Multilingual courses

[天氣紀錄範例](examples/reading/course.json) 示範三語標題、自訂教學活動、討論講義與分版附件。這門課沒有實驗，簡報含兩道課堂提問。舊版課程仍可使用原本的輸入格式。

The [weather example](examples/reading/course.json) uses titles in three languages, custom activities, an external reading and separate resources for each edition. It includes two discussion questions in the slides and skips the lab. Existing 1.0 inputs still work.

完成下方環境設定後，在專案根目錄執行。 / After the setup below, run from the project root.

```sh
python coursebind.py create examples/reading/course.json courses/WX
cd courses/WX
python coursebind.py export pptx
python coursebind.py build
python coursebind.py verify
```

[選用欄位與簡報匯出 / Optional fields and PPTX export](docs/Authoring.md)

## 看看生成結果 · Sample outputs

[![生成式 AI 基礎示範首頁 / Generative AI demo](docs/screenshots/demo.png)](examples/README.md)

[課程來源 / Course JSON](examples/GAI/course.json) · [範例導覽 / Examples](examples/README.md) · [建置及發布 / Build and publish](examples/demo/README.md)

以一場虛構的圖書館活動，練習從原始紀錄撰寫和核對雙語公告。兩個階段共 12 小時，包含 6 份講師簡報、6 組實作和 30 題測驗。講師版與簡報包含解答。

Use a fictional library event to practice drafting and verifying bilingual announcements. The two-stage, 12-hour course includes six decks, six labs and 30 questions. The instructor edition and slides contain answers.

| 學員手冊 · Student | 講師指南 · Instructor |
|---|---|
| [![學員手冊畫面 / Student view](docs/screenshots/student.png)](docs/screenshots/student.png) | [![講師指南畫面 / Instructor view](docs/screenshots/instructor.png)](docs/screenshots/instructor.png) |

[實作畫面 / Lab](docs/screenshots/lab.png) · [測驗畫面 / Quiz](docs/screenshots/quiz.png) · [簡報封面 / Cover slide](docs/screenshots/slides.png) · [簡報內頁 / Lesson slide](docs/screenshots/lesson.png)

有示範 ZIP 時，解壓後直接開啟 index.html。從原始碼重建時，完成下方 Python 環境設定，在專案根目錄執行 `python examples/demo/build.py`，再開啟 `dist/demo/index.html`。不需 AI 帳號。

If you have the demo ZIP, extract it and open `index.html`. To build from source, set up Python as described below, run `python examples/demo/build.py` from the project root and open `dist/demo/index.html`. No AI account is required.

## 執行第一門課程 · Build your first course

下載並解壓到可寫入的位置，用 VS Code 開啟含 coursebind.py 的資料夾。需要 Python 3.12 以上。先執行 `python -m venv .venv`，在 macOS 或 Linux 執行 `source .venv/bin/activate`，Windows PowerShell 執行 `.venv\Scripts\Activate.ps1`。若系統使用 python3，建立環境時以 python3 取代 python。

Extract the project to a writable location. In VS Code, open the folder containing `coursebind.py`. Use Python 3.12 or later. Run `python -m venv .venv` (use `python3` if needed). Activate it with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell.

使用合成的收貨練習，不需要帳號、Git 或 AI 服務。首次安裝相依套件需要網路或本機套件快取。

The OPS sample uses synthetic receiving records and requires no account, Git installation or AI service. Installing dependencies requires network access or a local package cache.

```sh
python -m pip install .
python coursebind.py baseline
python coursebind.py create examples/OPS.json courses/OPS
cd courses/OPS
python coursebind.py sync
python coursebind.py check
python coursebind.py slides
python coursebind.py build
python coursebind.py verify
```

開啟課程內的 `site/student/index.html` 與 `site/instructor/index.html`。學員版含練習和題目，講師版另有答案與簡報。範例的時數與評量仍待核准，執行 `python coursebind.py preflight` 會列出阻塞並回傳非零狀態。此命令不發布網站。

From the course folder, open `site/student/index.html` for exercises and questions, and `site/instructor/index.html` for the additional keys and slides. The OPS sample leaves hours and assessment pending. Running `python coursebind.py preflight` lists blockers and exits with a nonzero status. It never publishes the site.

## 建立自己的教材 · Create your own materials

- **手動編寫**　回到專案根目錄，另存 examples/starter/course.json，依欄位手冊修改後執行 `python coursebind.py create my-course.json courses/MyCourse`。目的地必須是新資料夾。<br>
  **Manual authoring**  In the project root, save a copy of `examples/starter/course.json` as `my-course.json`. Edit it using the field guide, then run `python coursebind.py create my-course.json courses/MyCourse`. Choose a destination that does not exist yet.
- **AI 編寫**　Copilot 使用 `/coursebind`，Codex 使用 `$coursebind`，加上主題、學員與課程規模。兩者共用 [編寫流程](docs/ai_authoring/WORKFLOW.md)。使用的 AI 服務可能處理你提供的內容，請先確認資料適合分享。<br>
  **AI authoring**  Use `/coursebind` in Copilot or `$coursebind` in Codex, followed by the topic, audience and scope. Both use the [same workflow](docs/ai_authoring/WORKFLOW.md). Confirm that you may share your material with the AI service before submitting it.
- **後續修訂**　直接開啟已建立的課程，在瀏覽器閱讀 `Authoring.html`，或在編輯器閱讀 `AUTHORING.md`。若移到其他電腦，依該課程的 pyproject.toml 重新建立 Python 環境，勿複製虛擬環境。slides 保留既有簡報，更新後須人工複核。<br>
  **Revisions**  In a generated course, open `Authoring.html` in a browser or read `AUTHORING.md` in an editor. On another machine, rebuild the environment from the course's `pyproject.toml` instead of copying the virtual environment. The `slides` command preserves existing decks. Review them manually after edits.

## 測試與維護 · Tests and maintenance

含 Mermaid 的教材及整合測試需要 Chromium。回到專案根目錄執行以下命令。

Mermaid diagrams and integration tests require Chromium. Return to the project root and run the following commands.

```sh
python -m playwright install chromium
python coursebind.py test
```

更新教材文字請改 [Markdown 來源](docs/Authoring.md)，不要手改生成的 HTML。若修改指南、互動腳本或產生器，執行 `python tooling/build_authoring.py` 重建離線 HTML，並一併提交重建結果。重建需要 Chromium；閱讀指南及建立獨立課程不需要重建。<br>
Edit the [Markdown source](docs/Authoring.md), not the generated HTML, to update the guide text. After changing the guide, interactive script or generator, run `python tooling/build_authoring.py` and include the rebuilt HTML in the change. Regeneration needs Chromium; reading the guide or creating a standalone course does not.

- [工具與檔案清單 / Tools and manifest](tooling/README.md) · [驗證紀錄 / Validation](docs/VALIDATION.md) · [第三方元件 / Third-party software](NOTICE.md)
- 只處理可信的本機教材。將個人草稿存於 authoring/，生成的課程存於 courses/。這兩個目錄預設由 Git 忽略，請自行備份。不要將含講師解答的完整資料夾交給學員。<br>
  Use trusted local materials only. Keep drafts in `authoring/` and generated courses in `courses/`. Git ignores both folders by default, so back them up separately. Never give students the complete folder containing answer keys.

## 授權 · License

本專案的原創程式碼、文件、範本及示例採用 [MIT License](LICENSE)。散布軟體副本或其實質部分時請保留著作權及授權聲明。你自行撰寫的教材可另行決定授權方式。第三方元件依各自的授權條款使用，詳見 [NOTICE.md](NOTICE.md)。

The [MIT License](LICENSE) covers original code, documentation, templates and examples. Retain the copyright and permission notices when distributing copies or substantial portions of the software. You may choose a license for your own course content. See [third-party notices](NOTICE.md) for other components.
