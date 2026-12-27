# @NAME@

草案，限內部預覽。 / Internal draft.

## Start here / 使用方式
開啟 Start_Here.html，依照「準備環境」設定。請先在本目錄使用 uv sync 或在啟用的虛擬環境執行 python -m pip install .，再選擇本機 Python 解譯器。 / Follow “Set up Python” in Start_Here.html. Run uv sync here or activate a virtual environment and run python -m pip install . before selecting the local interpreter.

[課綱 / Curriculum](00_Program_Management/Curriculum_Overview.md) · [排程 / Schedule](00_Program_Management/Training_Schedule.md)

## Training resources / 教材索引

| Resource / 資源 | Scope / 範圍 |
|---|---|
| [Curriculum Specification / 課程規格](00_Program_Management/Curriculum_Overview.md) | @MODULES@ / @HOURS@ |
| [Instructor Guide / 講師講義](06_Instructor_Resources/Instructor_Guide_Index.md) | @COUNT@ |
| [Presentation / 授課簡報](06_Instructor_Resources/Presentation_Index.md) | @DECKS@ PPTX / @SLIDES@ |
| [Student Handbook / 學員教材](06_Instructor_Resources/Student_Handbook_Index.md) | @COUNT@ |
| [Lab Guide & Environment / 實驗](06_Instructor_Resources/Lab_Guide_Index.md) | @LABS@ |
| [Question Bank / 題庫](05_Assessment_and_Certification/Question_Bank_Index.md) | @QUESTIONS@ / @KEYS@ |
| [Practical Assessment / 實作評鑑](05_Assessment_and_Certification/Practical_Assessment_Kit/Index.md) | @RUBRICS@ / @GATES@ |
| [Capstone / 專題](04_Capstone_Projects/Project_Catalog.md) | @PROJECTS@ / [@DELIVERABLES@](04_Capstone_Projects/Deliverable_Register.md) |

## 新手開始 / Adding or updating material
核對來源與核准狀態。新增模組時，複製一筆 course.json 模組，使用新 ID 後執行同步。 / Check sources and approvals, duplicate a module with a unique ID and sync.

### Files to edit / 編輯來源
course.json 管理共同欄位和題庫。章節內可補寫教學細節，遇衝突須人工比對。 / Maintain shared fields and questions in course.json. Add teaching details within sections and compare conflicting edits manually.

### Material architecture / 教材架構
課綱 → 模組 → 索引與評量 → 雙版網站。 / Curriculum → modules → indexes and assessments → two editions.

### Authoring sequence / 維護順序
確認來源 → 同步 → 審核雙語、題庫與實驗 → 建置 → 檢查分版 → 人工審查。 / Confirm sources, sync, review materials, build and verify both editions before human review.

## Run / 執行
`python coursebind.py sync` → `python coursebind.py check`

詳見根目錄 AUTHORING.md。執行 `python coursebind.py slides` 製作缺少的講師簡報。 / See AUTHORING.md in the course root. Run `python coursebind.py slides` to generate missing instructor decks.

## HTML edition / HTML 版本
`python coursebind.py build` → `python coursebind.py verify`

## Distribution & boundaries / 發行及使用限制
合成桌面推演，未核准正式發行、評分或授證。 / Synthetic tabletop exercise. Release, scoring and certification pending approval.
