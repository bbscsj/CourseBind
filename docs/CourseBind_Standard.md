# CourseBind 課程規格 · Course standard

## 課程範圍 · Scope

每門課程記錄目標、受眾、先備能力、階段與模組。區分規劃時數和核定時數。教材來源、案例和評量須可查核。合成資料註明用途與限制。預設為桌上推演，實機操作須另行確認環境、權限、停止條件與復原程序。

Record the audience, goals, prerequisites, stages and modules. Distinguish planned hours from approved hours. Make sources, examples and assessments traceable. Label synthetic data and its limitations. Use tabletop exercises by default. Confirm equipment, access, stop conditions and recovery procedures before live work.

## 資料契約 · Data contract

- course.json 是共同來源，欄位見 tooling/schemas/course.schema.json。prefix 以大寫英文字母開頭，共 2 至 12 碼大寫英數字。模組 ID 為代號、連字號、階段 1 至 9 和兩位序號 01 至 99。各模組 ID 唯一。<br>
  Use course.json as the shared source and tooling/schemas/course.schema.json for field definitions. A prefix starts with an uppercase letter and contains 2–12 uppercase letters or digits. Each unique ID combines the prefix, a hyphen, stage 1–9 and sequence 01–99.
- 時數填正數或「待核准 / Pending」。核心知識、示例、練習使用不同情境，解答須能從題目推導。提供繁體中文及英文，核對單位和條件。<br>
  Use a positive number of hours or the exact string `待核准 / Pending`. Give distinct explanations, examples and exercises. Make answers derivable from the task. Check units and conditions in Traditional Chinese and English.
- 啟用測驗時至少一題。傳統格式建議五組問答，依序檢查知識、情境、判斷、實作及例外處理。學員可見的案例可附解法，獨立練習的預期結果及題庫解答只放講師版。<br>
  Enabled quizzes require one or more questions. For legacy courses, use five question–answer pairs per module in order of knowledge, scenario, judgment, practice and exceptions. Worked examples may include solutions. Reserve independent exercise results and quiz keys for instructors.
- 依 features 決定輸出，預設包含講師指南、學員手冊、實驗指引、學習單、簡報大綱及評量索引。簡報由 slides 命令補齊。課綱與網站版本的索引由程式同步。<br>
  Use features to select materials. By default, generate instructor guides, student handbooks, lab guides, worksheets, presentation outlines and assessment links. Use slides to add missing decks. The generator synchronizes curriculum and website indexes.

## 編寫與交接 · Authoring and handoff

讀取 docs/ai_authoring/WORKFLOW.md 進行規劃、編寫和審查。課程建立後直接維護該課程內的 course.json 與教材，保留 .generated.json。分開保存人工作業和生成檔案。同步發現衝突時先比對新舊內容。更名或刪除模組前核對所有連結、評量及索引。

Use docs/ai_authoring/WORKFLOW.md for planning, writing and review. Once a course exists, maintain its own course.json and materials. Preserve .generated.json and keep manual edits separate from generated copies. Compare versions before resolving sync conflicts. Check links, assessments and indexes before renaming or removing a module.

## 檢查與分發 · Checks and distribution

1. 依序執行 sync、check、slides、build、verify。記錄命令、範圍、未完成事項和實際結果。<br>
   Run sync, check, slides, build and verify in order. Record the commands, scope, outstanding work and observed results.
2. 校對簡報、雙語內容、引用、答案、練習可行性與學員版附件，逐項確認教學目標有對應證據。自動檢查不能判定翻譯品質或課程內容正確性。<br>
   Review decks, translations, references, answers, exercise feasibility and student attachments. Match each objective to evidence. Automated checks cannot establish translation quality or factual accuracy.
3. 以 policy 建立評量提案，審查後才可匯出正式題庫。禁止代填核准人、分數與核准依據。執行 preflight 後由課程負責人決定是否發行。工具不會自動上傳、評分或授證。<br>
   Create an assessment proposal with policy and obtain approval before exporting official banks. Never invent reviewers, scores or approval references. The course owner decides on release after preflight. The tool does not upload, grade or certify automatically.
4. 向學員交付時，只選取審閱後的 site/student 內容。完整課程目錄、講師版、建置快取、原始資料及備份均需分開保存。<br>
   Distribute only reviewed site/student files to students. Store the full course, instructor edition, build caches, sources and backups separately.
