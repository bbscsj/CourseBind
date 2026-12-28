# 新增與維護教材 / Authoring

## 從你的任務開始 / Start with your task

- **[新增課程 / Create a course](#quick-start)**：從一個完整的 `course.json` 開始，做出學員版與講師版。 / Start with a complete `course.json` and build both editions.
- **[維護既有課程 / Update a course](#maintenance)**：找出應該修改的來源檔案，再同步與驗證。 / Find the source file to edit, then sync and verify.
- **[自訂講義 / Customize a handout](#documents)**：在互動教學中開啟 `documents` 節點，查看文件角色、模式與來源。 / Open the `documents` node to explore roles, modes and sources.
- **[加入附件 / Attach files](#assets)**：在互動教學中查看 `assets` 與 `course_assets`，了解模組附件和全課程共用附件的差別。 / Explore `assets` and `course_assets` for module and shared course attachments.
- **[查看欄位階層 / Explore the field tree](#course-fields)**：先找欄位在哪一層，再展開用途與填寫方式。 / Find where a field belongs, then expand its group to see what to enter.

<a id="quick-start"></a>

## 1. 快速開始：從一課到兩版網站 / Quick start: one module, two sites

`course.json` 是課程的共同來源：根層描述整門課，`modules` 陣列中的每筆資料描述一堂課。請用 UTF-8，只處理可信的素材。若根目錄已有 `defaults/`，代表課程已建立，**不要再跑 `create`**。

`course.json` is the shared source: root fields describe the course, and each `modules` entry describes one lesson. Use UTF-8 and trusted sources. If your root already contains `defaults/`, the course exists: **do not rerun `create`**.

**先看流程 / Workflow at a glance**

```mermaid
flowchart TD
    new["新課程 / New course"] -->|create| source["獨立課程 course.json / Standalone source"]
    existing["既有課程 / Existing course"] -->|直接維護 / Edit in place| source
    source -->|sync → check → slides| materials["教材與簡報 / Materials and decks"]
    materials -->|build → verify| student["學員版 / Student site"]
    materials -->|build → verify| instructor["講師版 / Instructor site"]
```

`preflight` 列出交付阻塞；是否發布仍由課程負責人決定。 / `preflight` reports release blockers; the course owner still decides whether to release.

先展開[完整範例](#full-example)，將內容存成工具根目錄的 `my-course.json`。使用已依 `pyproject.toml` 安裝相依套件的 Python 3.12+ 環境；在工具根目錄執行前兩行，`cd` 之後在新課程根目錄執行。若環境的指令是 `python3`，請用它取代 `python`。

Expand the [complete example](#full-example) and save it as `my-course.json` in the toolkit root. Use Python 3.12+ with the dependencies from `pyproject.toml` installed. Run the first two commands in the toolkit root and the commands after `cd` in the generated course. Use `python3` instead of `python` if that is how your environment names the interpreter.

```sh
python coursebind.py baseline
python coursebind.py create my-course.json courses/WX
cd courses/WX
python coursebind.py sync
python coursebind.py check
python coursebind.py slides
python coursebind.py build
python coursebind.py verify
python coursebind.py preflight
```

先打開 `site/student/index.html` 和 `site/instructor/index.html` 比對。這個範例的建置可驗證，但 `preflight` 應因時數或核准未完成而回傳非零狀態；它不會發布。如果還在編課綱、尚未建立課程，請用 `docs/ai_authoring/WORKFLOW.md` 的規劃與續作流程。

Compare `site/student/index.html` and `site/instructor/index.html`. This example can pass build verification, but `preflight` should exit nonzero because hours or approvals are still pending. It does not publish. If you are still drafting a curriculum and have not created a course, use the planning and handoff steps in `docs/ai_authoring/WORKFLOW.md`.

<a id="full-example"></a>

### 完整範例：一個模組的 `my-course.json` / Complete one-module example

這份範例關閉實驗與測驗，並用 `documents` 為學員手冊補一段討論。兩個附件都已在工具根目錄下的 `examples/reading/`：`course_assets` 把雨量 CSV 提供給兩版，模組的 `assets` 只把備註交給講師。請將 `my-course.json` 存在工具根目錄，讓相對路徑能找到附件。時數保持待核准。

This example disables labs and quizzes and uses `documents` to append a discussion to the student handbook. Both attachments are shipped under `examples/reading/` in the toolkit root: `course_assets` shares the rainfall CSV with both editions, while the module's `assets` keeps its notes instructor-only. Save `my-course.json` in the toolkit root so the relative paths resolve. Hours remain pending.

```json
{
  "prefix": "WX",
  "name": "閱讀天氣紀錄 / Reading weather records",
  "goal": "分辨零值和缺測值。 / Distinguish zero from missing data.",
  "features": {"lab": false, "quiz": false},
  "course_assets": [
    {
      "source": "examples/reading/weather.csv",
      "target": "weather.csv",
      "editions": ["student", "instructor"]
    }
  ],
  "modules": [
    {
      "id": "WX-101",
      "stage": 1,
      "hours": "待核准 / Pending",
      "title_zh": "讀懂雨量紀錄",
      "title_en": "Reading rainfall records",
      "documents": {
        "student_handbook": {
          "mode": "extended",
          "content": "## 延伸討論 / Further discussion\n\n還有哪些缺測原因？ / What else can cause a missing reading?"
        }
      },
      "assets": [
        {
          "type": "solution",
          "source": "examples/reading/notes.txt",
          "target": "facilitator-notes.txt",
          "editions": ["instructor"]
        }
      ],
      "topics": ["雨量 / Rainfall", "缺測 / Missing data"],
      "objective": "能從雨量表指出哪些日期有有效讀數。 / Identify dates with valid readings in a rainfall table.",
      "knowledge": "零是有效讀數；空白代表沒有讀數，不能當成零。 / Zero is a valid observation; a blank is not a reading.",
      "case": "週一記錄為零，週二儀器故障。只有週一有有效讀數。 / Monday recorded zero; the sensor failed on Tuesday. Only Monday has a valid reading.",
      "selfcheck": "為什麼不能把週二的空白填成零？ / Why should Tuesday's blank not be replaced with zero?",
      "source": "自製合成教學資料 / Synthetic classroom example"
    }
  ]
}
```

<a id="course-fields"></a>

## 2. 先找位置，再看欄位 / Explore the field tree

先選課程、階段或模組，再看你要修改的那組欄位。`stages` 和 `modules` 都在 `course.json` 根層；用 `modules[].stage` 對應 `stages[].id`，**不是**把模組放進 `stages` 裡。完整資料契約見 `tooling/schemas/course.schema.json`。

Start with the course, a stage or a module, then find the group you need. `stages` and `modules` are siblings at the root. Link `modules[].stage` to `stages[].id` rather than nesting modules inside stages. See `tooling/schemas/course.schema.json` for the full data contract.

<a id="example-tree"></a>

在離線 HTML 版中，節點旁的「必填／選填／條件必填／擇一」說明欄位規則；「範例未填」只代表本例未提供值。點選節點可查看更多說明。若無法操作互動樹，可直接看[完整 JSON](#full-example)或下方欄位說明。

In the offline HTML guide, the field badge shows whether a field is required, optional, conditional or one of a choice. “Not supplied” only means this example has no value. Select a node for details, or see the [complete JSON](#full-example) and field guide below if the interactive tree is unavailable.

<a id="course-reference"></a>

### 課程 `course.json`：整門課共用的資料 / Course-wide settings

- **必填 / Required · `prefix`**：整門課共用的代號，使用 2–12 碼大寫英數字，英文開頭，例如 `WX`。 / Use a 2–12 character uppercase alphanumeric course code starting with a letter.
- **必填 / Required · `name`**：顯示在首頁與課綱的課程名稱，可填雙語文字或語言對照物件。 / Name shown on the course home and in the curriculum. Use bilingual text or a locale map.
- **必填 / Required · `goal`**：描述學員完成整門課後能做到什麼，顯示在課程首頁與課綱。 / Describe what learners will be able to do after completing the course. Shown on the course home and in the curriculum.
- **必填 / Required · `modules`**：至少放一個模組。 / Include at least one module.
- **選填 / Optional · `total_hours`, `course_assets`**：可從模組加總時數，明填時需與下層一致；[共用附件](#assets)放 `course_assets`。 / Hours can be derived from the modules; explicit totals must agree. Use `course_assets` for [shared resources](#assets).
- **選填 / Optional · `features`**：`handbook`、`instructor_guide`、`lab`、`quiz`、`slides`、`capstone` 預設開啟。要關閉請用 `false`，不是 `"false"`。 / These six features default to on. Use the Boolean `false`, not a string, to turn one off.
- **選填 / Optional · `locales`, `default_locale`**：預設為 `["zh-TW", "en"]`，第一個語言先顯示；自訂預設語言必須在清單內。 / Defaults to `["zh-TW", "en"]` with the first locale displayed first. An explicit default must be on the list.
- **選填 / Optional · `metadata`, `delivery_mode`, `profile`, `schema_version`**：`metadata` 可填 `author`、`version`、`license`、`audience`、`difficulty`、`prerequisites`（字串陣列）。授課方式可填 `classroom`、`online`、`hybrid`、`self_paced`。`profile` 是分類標籤，`schema_version` 若填則用 `2.0.0`。 / Use metadata for authorship, version, license, audience, difficulty and a prerequisite list. Use one of the four delivery modes shown. `profile` is a label; if present, `schema_version` is `2.0.0`.

支援語言對照的欄位可填 `{"zh-TW": "觀察", "en": "Observation"}`，每份對照須涵蓋所有宣告語言。也可用 `"觀察 / Observation"` 填共用文字。工具不會翻譯，網站導覽仍為中英雙語。 / Locale maps must cover every declared locale. A bilingual plain string is shared text. CourseBind does not translate; site navigation remains bilingual.

<a id="stage-reference"></a>

### 階段 `stages[]`：為模組分組 / Stage groupings

- **選填 / Optional · `stages`**：省略時依模組的 `stage` 建立。若自行定義，每個階段須有整數 `id` 和雙語標題，並且與模組的分組一致。 / Omit to derive stages from module assignments. Explicit stages need an integer `id` and bilingual title, and must match the module groupings.
- **條件必填 / Conditional · `id`**：自行定義階段時必填，使用整數代號，須對應模組的 `stage`。 / Required for an explicit stage. Its integer ID must match the modules' `stage`.
- **擇一 / Choose one · `title_zh` + `title_en` 或 / or `title`**：自行定義階段時，填中英標題兩欄，或用一個語言對照物件。 / For an explicit stage, use the bilingual title pair or one locale map.
- **選填 / Optional · `hours`, `delivery_mix`**：時數可由該階段的模組加總；未核准用 `pending` 或 `待核准 / Pending`。活動配置的格式與模組相同。 / Hours can be derived from the modules in the stage; use either pending value when not approved. Delivery mix uses the same format as a module.

<a id="module-reference"></a>

### 模組 `modules[]`：一堂課的內容 / What belongs to one lesson

#### 基本資料：`id`、`stage`、標題與時數 / Identity, title and hours

- **必填 / Required · `id`, `stage`**：`WX-101` 是 `WX` 第 1 階段第 01 課。階段 1–9、序號 01–99，ID 必須唯一並與 `stage` 相符。 / `WX-101` is stage 1, sequence 01 in `WX`. Use stages 1–9 and sequences 01–99. IDs must be unique and match `stage`.
- **擇一 / Choose one · `title_zh` + `title_en` 或 / or `title`**：選擇中英標題兩欄，或一個語言對照物件。不要加換行或 Markdown 連結。 / Use the bilingual title pair or one locale map. Avoid line breaks and Markdown links.
- **必填 / Required · `hours`**：填核准的正數，未核准則填待核准值。 / Use approved positive hours or a pending value.
- **選填 / Optional · `delivery_mix`**：例如 `{"theory": 3, "field": 3}`；已知時數須加總一致，活動名稱用小寫英文字母開頭，可含數字與底線。 / Known totals must match. Activity names start with a lowercase letter and may include digits and underscores.

#### 教學內容：主題、目標、知識與案例 / Topics, outcomes, concepts and cases

- **必填 / Required · `topics`, `objective`**：至少列一個主題；目標寫學員能展示的成果。 / List at least one topic and state an observable outcome.
- **必填 / Required · `knowledge`, `case`**：分開寫原理與限制，以及一個具體的已解案例。 / Explain concepts and limits separately from a worked example.
- **必填 / Required · `selfcheck`, `source`**：填自查問題、可追溯的來源、版本或核准狀態。來源可能出現在學員版，不填機密。 / Include a self-check and a traceable source, version or approval status. Sources may be student-facing; omit confidential information.

#### 教材和附件：`documents`、`assets` / Lesson documents and attachments

- **選填 / Optional · `documents`**：決定要保留、補充或取代哪一份教材。使用自訂教材不會免除其他必填欄位。見[自訂文件](#documents)。 / Keep, append to or replace a template. Custom lessons do not waive other required fields. See [custom documents](#documents).
- **選填 / Optional · `assets`**：提供某一模組專用的圖、資料檔或講師附件；整門課共用的內容用根層 `course_assets`。見[附件設定](#assets)。 / Attach images, data files or instructor resources for one module; use root `course_assets` for shared files. See [assets](#assets).

#### 實驗與評量：依功能開關填寫 / Labs and assessment

- **條件必填 / Conditional · `exercise`, `practice`, `evidence`, `expected`, `exception`**：`lab` 開啟時必填。填不同於已解案例的練習資料、操作步驟、交付證據、講師用預期結果與例外處置。預設採桌上推演。 / Required when `lab` is on. Supply a separate exercise dataset, steps, evidence, instructor-only expected results and exception handling. Default to tabletop exercises.
- **條件必填 / Conditional · `qa`**：`quiz` 開啟時至少一題，答案只給講師。可用舊版 `[題目, 答案]` 或含 `type`、`question`、`answer` 的物件；題型為 `single_choice`、`multiple_choice`、`true_false`、`short_answer`、`scenario`、`practical`、`essay`。選擇題至少兩個不同的 `options`。 / Required when `quiz` is on. Supply at least one item, with instructor-only answers. Use legacy pairs or structured questions with one of the listed types. Choice questions need at least two distinct options.
- **選填 / Optional · `slide_questions`**：設為 `true` 可把已啟用的測驗題加入簡報，答案只進講師備註。 / Set to `true` to add enabled quiz prompts to the slides, with answers in the speaker notes only.

<a id="documents"></a>

## 3. 自訂文件 `documents`：選角色、模式與來源 / Custom documents: role, mode and source

把 `documents` 放在要自訂的 `modules[]` 那一筆。只想改一份，就只設定那一份；其他已啟用的文件照常使用模板。

Put `documents` in the module you want to customize. Configure only the files you want to change; other enabled documents still use their templates.

| `mode` | 何時使用 / When to use it | 來源 / Source |
| --- | --- | --- |
| `generated` | 想保留模板；也可直接省略該角色。 / Keep the template; omitting the role does the same. | 不填 / None |
| `extended` | 想保留模板，再加閱讀材料、補充案例或討論。 / Keep the template and append reading, cases or discussion. | `file` 或 / or `content` |
| `custom` | 已有完整講義，要整份取代模板。其他 JSON 欄位仍用於課綱及未被取代的輸出。 / Replace the whole document. Other JSON fields still feed the curriculum and outputs you did not replace. | `file` 或 / or `content` |

`file` 是 UTF-8 `.md` 檔案的相對路徑；`content` 是直接放在 JSON 裡的 Markdown。兩者擇一。角色值若直接填字串，會視為 `custom` 的內嵌內容，**不是檔名**。`custom` 的第一行必須以 `# ` 開頭；`extended` 不需另起一級標題。雙語課程請讓每個 `##` 章節內也有中英文內容。

`file` is a relative path to a UTF-8 `.md` file; `content` is inline Markdown. Choose one. A string supplied directly as a role's value is inline custom content, **not a filename**. A custom document must start with `# `; an extension does not need its own level-one heading. For bilingual courses, write both languages in each `##` section.

- **選填 / Optional · `mode`**：指定 `generated`、`extended` 或 `custom`；有 `file` 或 `content` 時省略 `mode` 等同 `custom`。 / Select `generated`, `extended` or `custom`. With `file` or `content`, omitting the mode means `custom`.
- **擇一 / Choose one · `file`, `content`**：`custom` 與 `extended` 要填其中一個，不要同時填。`generated` 不需要兩者。 / For `custom` and `extended`, provide one, not both. `generated` needs neither.

### 可選角色與預設分版 / Roles and default site editions

| `documents` 的鍵 / Key | 生成檔名 / Output file | 網站版本 / Site editions | 受哪個開關控制 / Feature |
| --- | --- | --- | --- |
| `student_handbook` | `Student_Handbook.md` | 學員、講師 / Both | `handbook` |
| `instructor_guide` | `Instructor_Guide.md` | 講師 / Instructor | `instructor_guide` |
| `module_specification` | `Module_Specification.md` | 學員、講師 / Both | 無 / None |
| `presentation_outline` | `Presentation_Outline.md` | 講師 / Instructor | `slides` |
| `lab_guide` | `Lab_Guide.md` | 學員、講師 / Both | `lab` |
| `worksheet` | `lab/worksheet.md` | 學員、講師 / Both | `lab` |
| `assessment_link` | `Assessment_Link.md` | 講師 / Instructor | `quiz` |
| `practical_assessment_link` | `Practical_Assessment_Link.md` | 講師 / Instructor | `lab` |

也可用表中的生成檔名當鍵，但不可同時用角色與檔名設定同一文件。不要設定已關閉的角色。學員可見的講義、規格與學習單不可包含獨立練習或題庫答案。

You can use an output filename as the key instead, but do not configure the same document twice. Do not configure a disabled role. Never place independent exercise or quiz answers in a student-facing handbook, specification or worksheet.

### 範例：四份外部 Markdown 取代模板 / Example: replace four templates with Markdown files

這是可放進模組的 `documents` 片段，不是完整課程。以下以 `WX-101` 示範：

This is a `documents` fragment for the `WX-101` module, not a complete course:

```json
{
  "documents": {
    "instructor_guide": {"mode": "custom", "file": "WX-101/instructor_guide.md"},
    "student_handbook": {"mode": "custom", "file": "WX-101/student_handbook.md"},
    "module_specification": {"mode": "custom", "file": "WX-101/module_specification.md"},
    "presentation_outline": {"mode": "custom", "file": "WX-101/presentation_outline.md"}
  }
}
```

**路徑怎麼變？ / How does the path change?** `file` 填的值不變，改變的是工具尋找檔案的起點。 / The `file` value stays the same; CourseBind looks for it in a different directory.

```mermaid
flowchart TD
    draft["建立前：JSON 所在目錄 / Before: JSON directory"] -->|加上 file 值 / Append file| original["WX-101/student_handbook.md"]
    original -->|create 複製 / Copy| copy["inputs/WX-101/student_handbook.md"]
    course["建立後：課程的 inputs/ / After: course inputs/"] -->|加上同一個 file 值 / Append the same file| copy
    copy -->|sync| output["生成教材 / Generated Student_Handbook.md"]
```

| 時機 / When | 不變的 JSON 值 / JSON value stays the same | 實際檔案位置 / Where the file goes |
| --- | --- | --- |
| `create` 前 / Before `create` | `"file": "WX-101/student_handbook.md"` | `my-course.json` 旁的 `WX-101/student_handbook.md` / Relative to `my-course.json` |
| `create` 後 / After `create` | `"file": "WX-101/student_handbook.md"` | `courses/WX/inputs/WX-101/student_handbook.md` / Under the generated course's `inputs/` |

`create` 會複製來源檔進新課程的 `inputs/`，保留相對路徑與 JSON 值。日後修改新課程內那份來源，執行 `sync`。通常不要把 `inputs/` 寫進 `file`；例如填 `inputs/WX-101/student_handbook.md` 會讓獨立課程從 `inputs/inputs/WX-101/student_handbook.md` 讀取。請用 `/` 分隔，勿用絕對路徑、`..`、空白或符號連結。內嵌的 `content` 不需要檔案路徑。

`create` copies sources into the new course's `inputs/`, preserving the relative path and JSON value. Edit the new course's copy and run `sync`. Usually leave `inputs/` out of `file`: including it makes the standalone course look under `inputs/inputs/`. Use `/` separators, without absolute paths, `..`, spaces or symlinks. Inline `content` does not use a file path.

### 範例：只在模板後補一段 / Example: append to the template

```json
{
  "documents": {
    "student_handbook": {
      "mode": "extended",
      "content": "## 延伸討論 / Further discussion\n\n還有哪些缺測原因？ / What else can cause a missing reading?"
    }
  }
}
```

### 簡報大綱有額外規則 / Slide outlines have extra rules

`custom` 大綱仍須以 `# ` 開頭，並至少有一節 `##`，節內需有投影片正文。每節從新頁開始，過長會分頁。可以用 `中文 / English` 分隔文字，`> ` 開頭的行只進入講師備註。若設 `slide_questions: true`，已啟用的測驗題會附在末尾，答案只放講師備註。

A custom outline still starts with `# ` and needs at least one `##` section with visible slide text. Each section starts a new slide; longer sections paginate. Use `中文 / English` for paired text and `> ` for speaker notes only. With `slide_questions: true`, enabled quiz questions appear at the end and their answers stay in the notes.

```markdown
# 讀懂雨量紀錄 / Reading rainfall records

## 零值與缺測 / Zero and missing data

零是有效讀數。 / Zero is a valid reading.
> 請學員指出哪天沒有讀數。 / Ask learners to identify the day without a reading.
```

`slides` 與 `export pptx` 都只補缺少的 `Presentation.pptx`，不覆寫既有簡報。若要重建，先把舊檔備份到課程外，再執行維護流程。人工核對雙語內容、版面與講師備註；檢查指令不會比較簡報與大綱的語意。可用 `python coursebind.py pptx <PPTX 路徑>` 單獨檢查一份，或在 VS Code 選「匯出簡報 / Export PPTX」。自訂 PPTX 版型時，保留內附範本的封面、內容版型、文字欄位與備註結構。

Both `slides` and `export pptx` create missing decks only, as does **Export PPTX** in VS Code. To regenerate, back up the old deck outside the course before running the maintenance sequence. Review bilingual content, layout and speaker notes manually; the checker does not compare meaning. Check one deck with `python coursebind.py pptx <path>`. If customizing the PPTX template, preserve the cover, body layout, text fields and note structure.

<a id="assets"></a>

## 4. 附件 `assets`：附檔不等於改講義 / Assets: attach files without replacing a document

共用附件填根層 `course_assets`；模組專用附件填模組的 `assets`。兩者都是物件陣列。

Use the root `course_assets` array for shared files and a module's `assets` array for its own files. Both are arrays of objects.

```json
{
  "assets": [
    {
      "type": "solution",
      "source": "examples/reading/notes.txt",
      "target": "facilitator-notes.txt",
      "editions": ["instructor"]
    }
  ]
}
```

| 欄位 / Field | 用法 / Use |
| --- | --- |
| `source` | **必填 / Required**。路徑基準與 `documents.file` 相同：建立前相對於來源 JSON，建立後相對於 `inputs/`。 / Same path rules as `documents.file`: relative to the source JSON before creation and to `inputs/` afterward. |
| `target` | **必填 / Required**。輸出到 `resources/shared/` 或 `resources/<模組 ID>/` 下的相對路徑；同範圍不可重複。 / Path under `resources/shared/` or `resources/<module ID>/`; unique within that scope. |
| `editions` | **必填 / Required**。明列 `student`、`instructor` 或兩者。`type: "solution"` 只能給講師。 / List `student`, `instructor` or both. A solution must be instructor-only. |
| `type` | **選填 / Optional**。標為 `solution` 時只允許出現在講師版。 / Use `solution` for instructor-only material. |
| `copy`, `license`, `title_zh`, `title_en` | **選填 / Optional**。`copy` 預設為 `true`，設為 `false` 則不帶入附件。可記錄授權與顯示名稱。 / `copy` defaults to `true`; set it to `false` to omit the asset. Record rights and display titles when relevant. |

要改講義正文請用 [`documents`](#documents)，不要把 `.md`、`.html` 等當作附件。引用圖片或資料表時，建置後在兩版網站分別打開連結；二進位附件的內容與授權仍須人工檢查。

Use [`documents`](#documents) for lesson text instead of attaching `.md` or `.html` files. After building, open linked images and data files in both editions. Review binary content and licensing manually.

<a id="maintenance"></a>

## 5. 維護既有課程：該改哪個檔案？ / Maintenance: what should I edit?

| 想改什麼 / Goal | 改哪裡 / What to edit |
| --- | --- |
| 課名、時數、目標、題目、教材索引 / Names, hours, outcomes, questions or indexes | 改獨立課程的 `course.json`，不要直接改生成索引。 / Edit the standalone `course.json`, not generated indexes. |
| 新增一堂課 / Add a lesson | 在 `modules` 新增一筆，使用新的 ID，核對 `stage`、課綱與評量；若有明訂的 `stages`，一併檢查。 / Add one `modules` entry with a unique ID; check the stage, curriculum and assessment, including any explicit `stages`. |
| 自訂講義或簡報大綱 / Custom handout or slide outline | 改 `inputs/` 內的來源 Markdown 或對應 `documents` 設定。 / Edit the source Markdown under `inputs/` or its `documents` entry. |
| 補充已生成的模組 Markdown / Add to generated module Markdown | 優先用 `extended`。若保留人工增補，可在原章節加入段落與三級標題，不改一、二級章節；備份以便日後合併。 / Prefer `extended`. If retaining manual additions, add paragraphs and level-three headings without changing level-one or level-two headings, and back up your edits for future merges. |
| 預覽單份教材 / Preview one file | 在 VS Code 用「預覽目前講義」，或執行 `python coursebind.py preview <Markdown 路徑>`。輸出到 `site/preview` 並保留舊預覽。 / Use the VS Code preview task or the CLI. Output goes to `site/preview` without replacing earlier previews. |

同步前先用 Git 或備份保留人工版本。`.generated.json` 記錄上次生成檔的摘要；**不要刪它來排除錯誤**。如果來源和對應的輸出都改了而 `sync` 回報衝突，先比對並備份人工稿，將改動納入來源，或從備份還原上次生成版，重新同步後再人工合併。模組更名、移除或關閉已生成的功能可能刪除教材，`sync` 不會替你做；請先核對連結、評量和索引。

Before syncing, commit or back up manual edits. `.generated.json` stores hashes of previously generated output; **do not delete it to bypass an error**. If both source and output changed and `sync` reports a conflict, compare and save the manual edit. Move the change into the source, or restore the last generated copy from a backup, sync, then merge manually. Sync does not remove outputs when a rename, deletion or disabled feature would discard them; review links, assessments and indexes first.

課程首頁的教材表由資料與輸出推算；`keys` 是答案檔數，簡報份數與頁數來自現有 PPTX。若有專題，在 `04_Capstone_Projects/Project_Catalog.md` 與 `04_Capstone_Projects/Deliverable_Register.md` 使用首欄為唯一 `ID`、列首尾為 `|` 的 Markdown 表格，再同步及檢查。

The course home counts keys as answer files and counts decks and slides from existing PPTX files. For capstones, use Markdown tables in the project catalog and deliverable register under `04_Capstone_Projects/`, with unique IDs in the first column and `|` at both ends of each row. Then sync and check.

<a id="release-checks"></a>

## 6. 檢查兩版與發布前核准 / Verify both editions and obtain approval

| 順序 / Order | 檢查重點 / What it does |
| --- | --- |
| `sync` → `check` | 更新草案，核對輸出、章節、題號、索引、學員允許清單與現有簡報。 / Refresh the draft and check required outputs, sections, question IDs, indexes, student allowlists and existing decks. |
| `slides` → `build` → `verify` | 補齊簡報、建置兩版、確認網站輸出是最新且符合檢查。若舊網站有人工作業，先備份整個 `site/`；直接呼叫 `site_builder` 會略過額外保護。 / Add missing decks, build both sites and verify current output. Back up `site/` if manually edited; invoking `site_builder` directly bypasses additional safeguards. |
| `preflight` | 列出正式交付阻塞；非零代表仍有項目待處理，通過也不代表已核准。 / Report release blockers. A nonzero exit means work remains; success is not approval. |

啟用測驗時，`policy` 會另產 `assessment_policy.proposed.json`，不覆寫同名提案。新課程的政策預設 `pending`。由課程負責人實際核准後，才在 `assessment_policy.json` 記錄 `status: "approved"`、`approved_by`、`reference` 與逐題的正整數 `points`、`target_evidence_cl`，保留對應的 `course_sha256`。這是本機核准紀錄，不驗證身分或簽章。

With quizzes enabled, `policy` writes a separate `assessment_policy.proposed.json` and refuses to overwrite an existing proposal. Policies start pending. Only after owner approval, record the approved status, reviewer, reference and positive integer scores and competency levels in `assessment_policy.json`, preserving the matching `course_sha256`. This local record does not verify identities or signatures.

核准後才用 `banks` 匯出 `05_Assessment_and_Certification/` 中的講師 `question_bank.json` 與不含 `answer` 欄位的 `student_questions.json`。兩者都不會自動加入學員網站。舊版匯出若內容不同，先備份移出，再檢查並重新匯出。

After approval, use `banks` to export the instructor `question_bank.json` and answer-free `student_questions.json` to `05_Assessment_and_Certification/`. Neither is automatically included in the student site. If older exports differ, back them up and move them outside the course before rechecking and exporting.

**人工驗收 / Manual review.** 自動檢查只做結構與初篩，例如雙語字元、內容長度與重複檢查，以及長度至少 16 字元的完整答案字串。它無法判定翻譯正確、答案改寫、截圖或授權。請分別抽查兩版首頁、導覽、附件、題庫與簡報，核對實驗可行性並記錄在 `VALIDATION.md`。只向學員交付已核准的 `site/student/`；不要交付整份課程、來源檔、講師版或失敗的部分建置。工具不會自動評分、發布或授證。

Automated checks screen structure, bilingual text, content length, repetition and complete answer strings of at least 16 characters. They cannot establish translation accuracy or reliably spot paraphrases, screenshots or rights issues. Review home pages, navigation, attachments, question separation, decks and lab feasibility; record results in `VALIDATION.md`. Distribute only the approved `site/student/`, never the full course, sources, instructor edition or a failed partial build. The tool does not automatically grade, publish or certify.
