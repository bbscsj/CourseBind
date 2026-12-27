# 從主題建立課程，或換工具接著寫 · Start from a topic or switch assistants

在 VS Code 開啟含 coursebind.py 的專案根目錄。先依 [README](../README.md) 備妥 Python。使用已登入的 Copilot 或 Codex 即可，專案本身不呼叫模型 API。AI 助手負責規劃及撰寫，Python 負責檢查、組裝及產生教材。模型服務可能需要網路及帳號權限。

Open the project root containing coursebind.py in VS Code. Set up Python using the [README](../README.md). Sign in to Copilot or Codex. The assistant plans and writes the content. Python checks, assembles and generates the materials. CourseBind makes no model API calls. Your assistant may need network access and account permissions.

## 第一次使用 · First run

在 Copilot Chat 的 Agent 模式輸入下列訊息。若希望先看課綱，改用 `/coursebind-plan`。

In Copilot Chat, use Agent mode and enter the following request. For a plan only, use `/coursebind-plan`.

> /coursebind 為新進製造工程師設計「產線資料品質」課程，代號 DQ，分兩階段四個模組。用合成資料，提供中英講義、桌上練習、講師解答與每模組五題評量。請完成草案和網站，時數待核准。
>
> /coursebind Design a course on production data quality for new manufacturing engineers. Use DQ as the prefix with two stages and four modules. Use synthetic data. Provide bilingual handouts, tabletop exercises, instructor keys and five questions per module. Build the draft and sites. Leave hours pending.

使用 Codex CLI 或 IDE 時，將第一個詞換成 `$coursebind`。若清單未載入，直接輸入「請讀取 docs/ai_authoring/WORKFLOW.md 並依此規劃及生成課程」，再附上需求。可從兩個入口各試一次「只列出目前的工作區類型、規範與下一個模組，不更動教材」確認實際載入情形。

In Codex CLI or your IDE, replace the first word with `$coursebind`. If the shortcut is unavailable, ask the assistant to “Read docs/ai_authoring/WORKFLOW.md and use it to plan and generate this course,” then add your request. Test either assistant with “List the workspace type, applicable standard and next module without changing any materials.”

| 工作 / Task | VS Code Copilot | Codex |
|---|---|---|
| 規劃 / Plan | `/coursebind-plan` 加需求 / add your brief | `$coursebind 只規劃課綱` / `$coursebind plan only` 加需求 / add your brief |
| 生成或續作 / Generate or resume | `/coursebind-generate 接續 authoring/DQ`<br>`/coursebind-generate resume authoring/DQ` | `$coursebind 接續 authoring/DQ`<br>`$coursebind resume authoring/DQ` |
| 審查 / Review | `/coursebind-review authoring/DQ` | `$coursebind 只審查 authoring/DQ`<br>`$coursebind review only authoring/DQ` |

## 接續工作 · Resume work

在同一份工作區接續即可。換電腦時要自行同步整個草稿目錄與已建立的獨立課程。`courses/` 預設被 Git 忽略。只傳 generation_status.json 無法還原教材。避免兩個工具同時寫入同一模組。把含講師答案的檔案留在受限工作區，勿將草稿目錄公開。

Use the same workspace. If moving computers, sync the entire draft directory and any standalone course. Git ignores courses/ by default. The generation_status.json file alone cannot restore a course. Avoid simultaneous writes to the same module. Restrict access to keys and keep drafts out of public repositories.

1. 在規範專案查看 [需求範例](../examples/starter/course_request.json)、[課綱範例](ai_authoring/plan.example.json) 和 [模組範例](../examples/OPS.json)。每一門課在 authoring/ 下另建資料夾。課綱的 modules 陣列列出模組，modules/ 資料夾每個 JSON 只存一個模組物件。<br>
   In the project root, read the [sample request](../examples/starter/course_request.json), [plan](ai_authoring/plan.example.json) and [modules](../examples/OPS.json). Give each course its own directory under authoring/. The plan lists modules in an array. Each JSON file in modules/ contains a single module object.
2. 讀取 decisions.md 與 review_report.md 了解尚未解決的內容問題。執行以下第一行重算進度。completed 表示已通過結構與文字檢查，內容仍需審查。檢查報錯時舊進度無效。<br>
   Read decisions.md and review_report.md for open issues. Run the first command below to recompute progress. Completed modules passed structure and text checks but still need review. Disregard old status if checks fail.
3. 所有模組備齊後再執行後兩行。若已有人改過合併檔，用 `--output authoring/DQ/revision-2.json` 保留兩份版本並先比較差異。<br>
   Run the last two commands only after all modules are present. If someone edited the assembled file, use `--output authoring/DQ/revision-2.json` and compare both versions before proceeding.

```sh
python coursebind.py progress authoring/DQ
python coursebind.py assemble authoring/DQ
python coursebind.py create authoring/DQ/course.json courses/DQ
```

建立後另開 courses/DQ，在該目錄依 AUTHORING.md 維護 course.json。新課程包含兩種入口與共用規範。六頁 PPTX 只補缺檔，既有簡報須自行核對。發布與評分仍須人工核准。

Open courses/DQ separately and maintain course.json using AUTHORING.md. Each course includes both assistant entry points and the shared standard. The slides command creates missing six-slide decks only. Review existing decks manually. Release and scoring require human approval.
