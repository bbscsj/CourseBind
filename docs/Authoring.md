# 新增與維護教材 / Authoring

先在課程根目錄建立 Git 版本或備份。編寫以 course.json 為共同來源，使用 UTF-8。只處理受信任的教材。 / Back up the course or commit it to Git before editing. Use course.json as the shared UTF-8 source. Work only with trusted materials.

## 欄位對照 · Field reference

| 欄位 / Field | 用途 / Purpose |
| --- | --- |
| prefix、name、goal | 2–12 碼大寫英數前綴，英文開頭。課名與整體目標採中英對照。<br>Use 2–12 uppercase letters or digits, starting with a letter. Supply a bilingual course name and goal. |
| modules[].id、stage | 例 OPS-201 是第 2 階段第 01 課。階段限 1–9，序號 01–99。<br>OPS-201 is the first module of stage 2. Stages range from 1 to 9 and sequence numbers from 01 to 99. |
| title_zh、title_en、hours | 中英文分欄。未核准時保留「待核准 / Pending」。核准後才填正數。各類時數分配及總時數仍須另核定。<br>Use separate Chinese and English titles. Keep unapproved hours as `待核准 / Pending`. Enter a positive number after approval. The time allocation and total need separate review. |
| topics、objective、knowledge | 主題清單、可觀察的學習目標、原理與限制。<br>List topics, observable outcomes, principles and limitations. |
| case、exercise、practice | 已解示例、另一組練習資料、要求學員採取的步驟。勿把練習解答放進學員欄位。<br>Give a worked example, a different exercise dataset and steps for students. Keep exercise answers out of student-facing fields. |
| selfcheck、evidence、exception | 自查問題、可核對的交付物、失敗狀況與處置。<br>Specify self-checks, verifiable deliverables and how to handle failures. |
| expected、qa | expected 是講師參考結果。舊版 qa 依知識、情境、判斷、實作、異常排列五組 [題目, 答案]。每個字串均需中英對照。<br>Keep expected results for instructors. Legacy courses use five bilingual [question, answer] pairs in order of knowledge, scenario, judgment, practice and exception handling. |
| source | 資料來源、版本、核准狀態。學員可見，勿填內部機密。<br>Provide source, version and approval status. Students can see this field. Exclude confidential information. |

## 日常指令 / Commands

1. 新增模組時在 modules 陣列複製一筆，改 ID、階段、課名及所有內容。修改既有課程時只改受影響欄位。<br>
   To add a module, duplicate an object in the modules array and replace its ID, stage, titles and content. When revising, edit only the affected fields.
2. 執行 `python coursebind.py sync` 更新草案。已人工修改且需同步更新的檔案會觸發衝突。先另存人工稿，從備份還原該檔的最後生成版本，執行同步後人工合併。保留 .generated.json。更名、移除模組須另外規劃。<br>
   Run `python coursebind.py sync`. If a generated file conflicts with a manual edit, save the edit separately, restore the last generated version from backup, sync and merge the edit manually. Keep `.generated.json`. Plan renames and removals separately.
3. `python coursebind.py check` 檢查必要檔案、章節、題號、索引、允許清單與簡報。課綱、題庫及索引請編輯共同資料後生成。可在模組 Markdown 原有章節補充段落與三級標題。<br>
   Run `python coursebind.py check` to verify files, sections, question IDs, indexes, allowlists and decks. Regenerate the curriculum, banks and indexes from shared data. Add paragraphs and level-three headings inside existing Markdown sections.
4. 在 VS Code 選取 Markdown，執行「預覽目前講義」。預覽依相對路徑存入 site/preview，重複預覽保留舊檔。<br>
   In VS Code, select a Markdown file and run the Preview task. Previews preserve relative paths under `site/preview`. Repeated previews keep older copies.
5. `python coursebind.py build` 建置兩版，`python coursebind.py verify` 重新驗證。直接執行 site_builder 會略過額外保護。若舊網站有人工作業，先將整個 site 另存再建置。<br>
   Run `python coursebind.py build` and then `python coursebind.py verify`. Running site_builder directly skips additional safeguards. Back up the entire site folder if someone has manually edited the output.
6. 人工抽查首頁、左右導覽、題庫隔離、雙語品質及實驗可行性，在 VALIDATION.md 記錄結果。任何失敗的建置都不可分發，即使已有部分 HTML。<br>
   Check the home page, navigation, answer separation, translation quality and lab feasibility. Record results in VALIDATION.md. Never distribute a failed or partial build.

## 簡報 / PowerPoint

在課程執行 `python coursebind.py slides`，或選 VS Code 的「建立缺少的簡報」。每個模組的 Presentation_Outline.md 至少需要一個 `##` 標題。每節開始新頁，長段落自動分頁。短段落可寫成「中文 / English」，也能用單一語言。每節以 `> ` 開頭的行只進入講師備註。也可以在 documents.presentation_outline 指定外部 Markdown。

Run `python coursebind.py slides` in a standalone course or select the Slides task. Use at least one `##` heading in Presentation_Outline.md. Each section starts a new slide. Long passages continue on additional slides. Use plain text or separate two languages with ` / `. Lines beginning with `> ` go into speaker notes only. Use documents.presentation_outline for an external Markdown outline.

在模組設定 `"slide_questions": true` 可將已啟用的測驗題目附在最後，答案僅放在對應的講師備註。簡報與備註只提供講師。既有檔案不會被覆寫。重建時請先將原簡報移到課程外備份，再執行 sync、slides、build、verify。

Set `"slide_questions": true` on a module to append enabled quiz questions with answers in the corresponding speaker notes. Keep decks instructor-only. Existing files are preserved. To regenerate, move the original deck outside the course as a backup, then run sync, slides, build and verify.

簡報使用 Python 標準函式庫及內附 templates/Presentation.pptx。調整版型請保留第一頁封面與第二頁內容版型的文字欄位及備註結構。每個用戶端以該課程 pyproject.toml 建立環境，詳見 Start_Here.html。單檔檢查用 `python coursebind.py pptx 檔案路徑`。

Slides use the Python standard library and templates/Presentation.pptx. Preserve the first two template slides, text fields and notes structure when modifying the template. Set up each client from the course pyproject.toml as explained in Start_Here.html. Check one deck with `python coursebind.py pptx path/to/file.pptx`.

更新講義後，既有簡報一律保留，請人工核對大綱、講者備註、雙語內容和版面。若需重新產生，先另存這個模組的舊簡報至專案外，再執行 sync、slides、build。現有檢查不會比對投影片與大綱的語意。

The generator preserves existing decks. Check the outline, speaker notes, both languages and layout manually. To regenerate a deck, move the old copy outside the project first, then run sync, slides and build. Checks do not compare the meaning of slides and outlines.

## 題庫與發布前檢查 · Question banks and release checks

1. 新課程的 assessment_policy.json 預設 pending，所有題目分數和能力等級留空。內容變動後執行 `python coursebind.py policy` 另產 assessment_policy.proposed.json，既有同名檔案會阻止寫入。<br>
   New courses start with a pending assessment_policy.json and empty scores and competency levels. After edits, run `python coursebind.py policy` to create assessment_policy.proposed.json. An existing proposal blocks writing.
2. 由課程負責人審查。取得核准後才可在對應版本的政策檔記錄 status 為 approved、approved_by 核准人、reference 核准依據，以及每題 points、target_evidence_cl 正整數。保留系統產生的 course_sha256 以比對內容。將審定檔存為 assessment_policy.json。此為本機聲明，不驗證身分或簽章。<br>
   After the course owner approves the policy, record status as approved, approved_by, reference and positive integer values for points and target_evidence_cl per question. Keep course_sha256 to match the reviewed content. Save the reviewed file as assessment_policy.json. The local record does not verify identities or signatures.
3. 執行 `python coursebind.py banks` 產出講師 question_bank.json 與不含 answer 欄位的 student_questions.json。兩者保留在 05_Assessment_and_Certification，不會自動加入學員網站。若已有舊版且內容不同，請備份後移出這兩份檔案，再重新驗證及匯出。<br>
   Run `python coursebind.py banks` to export question_bank.json for instructors and student_questions.json without answer fields. Both remain under 05_Assessment_and_Certification and are excluded from automatic student publishing. If older exports differ, back up both, move them aside and verify before exporting again.
4. 執行 build，再執行 `python coursebind.py preflight`。列出已知阻塞，非零狀態代表仍有項目待處理。通過也不能取代逐頁審查、教學試行與正式核准。<br>
   Run build, then `python coursebind.py preflight`. A nonzero exit indicates blockers. Even a successful check still requires page review, a teaching trial and formal approval.

## 檢查範圍 · What the checks cover

系統以中文字元、英文字母、長度和重複段落初篩教材。核心知識、案例及練習各至少 24 個非空白字元。單一章節可共用，三段全同會提示修改。語意、翻譯準確度和授課深度仍需人工審核。時數全部填妥後自動加總，理論、實驗、現場、評量分配仍待核定。

Checks look for Chinese characters, English letters, sufficient length and repeated content. Knowledge, case and exercise must each contain at least 24 non-whitespace characters. Reusing all three together triggers a warning. Review meaning, translations and depth manually. Once all hours are numeric, totals are calculated automatically. The allocation across theory, labs, fieldwork and assessment still needs approval.

## 使用邊界 · Distribution limits

網站僅供內部草稿預覽。學員清單由課綱產生，仍須人工核准。工具比對長度至少 16 字元的完整答案字串，無法保證辨識短答案、改寫、截圖或其他敏感內容。course.json、講師版及完整專案都含解答。正式發行需另依規範完成治理、評分、題庫 JSON、實驗與授權流程。評分及正式發行入口尚未提供。

Treat course sites as internal drafts until reviewed. The student allowlist comes from the curriculum and needs approval. The scanner compares complete answer strings of at least 16 characters and can miss shorter answers, paraphrases, screenshots and sensitive material. The course.json file, instructor site and full project contain answers. Complete governance, scoring, bank exports, labs and permissions before release. There is no automated grading or formal course release command.

## Training resources / 教材索引

課程 README 的雙欄表依序列出課程規格、講師講義、授課簡報、學員教材、實驗、題庫、實作評鑑與專題。各項連至對應索引，交付物另有連結。Sync 依課綱計算時數、題數、模組與階段數，依實際 PPTX 計算份數及頁數。keys 表示答案檔數。請於 04_Capstone_Projects 的 Project_Catalog.md 和 Deliverable_Register.md 以 ID 為第一欄填寫 Markdown 表格（每行首尾使用 |），每筆 ID 唯一。尚無資料時顯示待核准。修改後執行 sync、check、build。

The two-column README index links to the curriculum, instructor guides, decks, handbooks, labs, question banks, practical assessments and capstones. Deliverables have their own link. Sync counts hours, questions, modules and stages from the curriculum and decks and slides from actual PPTX files. Keys counts answer files. In 04_Capstone_Projects, use Markdown tables in Project_Catalog.md and Deliverable_Register.md. Start and end each row with a pipe and put a unique ID first. Empty registers show Pending. Run sync, check and build after editing.
## 2.0 選用設定 · Optional settings

舊版 OPS 與 GAI 輸入可直接建立新課程。請先備份舊課程，使用新目錄並比對人工修改。若改動教材種類會移除舊檔，sync 會停止。

Create a new course from existing OPS or GAI inputs. Back up the old course and compare manual edits in a fresh directory. Sync stops if disabling features would remove existing material.

### 課程與階段 · Course and stages

- `schema_version` 可填 `2.0.0`。用 `stages` 指定各階段的 id、title_zh、title_en 或 title 語言表。每個階段須至少有一個模組，且代號不重複。<br>
  Set optional `schema_version` to `2.0.0`. Give each stage a unique id and a bilingual title pair or a title map. Each stage must contain a module.
- `total_hours`、階段 hours 可省略。數值齊全時自動加總並核對。可用 `pending` 或舊版待核准字串。模組或階段的 `delivery_mix` 以小時為單位，例如 `{"theory": 0.25, "discussion": 0.75}`。活動名稱用小寫英文字母、數字與底線，首字母為英文。<br>
  Omit total and stage hours to derive them. Known totals must agree. Use `pending` or the legacy pending string for unknown hours. Delivery mix maps activity names to hours. Use lowercase names starting with a letter, optionally followed by digits or underscores.
- `delivery_mode` 支援 classroom、online、hybrid、self_paced。metadata 可記錄 author、version、license、audience、difficulty 及 prerequisites 陣列。profile 只是分類標記。<br>
  Select classroom, online, hybrid or self_paced delivery. Metadata records authorship, version, license, audience, difficulty and a list of prerequisites. Profile is a descriptive label.
- `locales` 如 `["zh-TW","en","ja"]`，`default_locale` 優先顯示。標題 title、課名 name、目標 goal、教材段落、主題及物件題目文字可按語言提供，例如 `{"zh-TW":"觀察","en":"Observation","ja":"観察"}`。每份語言表須含所有指定語言。<br>
  Localized maps for titles, course name, goal, lesson content, topics and structured question text must cover every declared locale. The default language appears first. Plain strings remain shared. Navigation stays Chinese and English. CourseBind does not translate supplied text.

### 教材與評量 · Materials and assessment

在 features 中設定 handbook、instructor_guide、lab、quiz、slides、capstone。預設全部開啟。關閉 lab 時可省略 exercise、practice、evidence、expected、exception。關閉 quiz 可省略 qa。簡報頁數依大綱及內容長度調整。

All six switches default to true. Disable lab to omit the five practice fields listed above. Disable quiz to omit qa. The outline and content length determine the slide count.

啟用測驗時至少一題。每題可用舊版陣列，或包含 type、question、answer 的物件。題型支援 single_choice、multiple_choice、true_false、short_answer、scenario、practical、essay。選擇題另需至少兩個不同的 options。答案為講師評閱文字，不自動評分。

An enabled quiz needs at least one item. Mix legacy pairs with objects containing type, question and answer. Choose from the seven types above. Choice questions need at least two distinct options. Answers are instructor reference text for manual review.

### 文件和資源 · Documents and assets

模組 documents 接受 student_handbook、instructor_guide、lab_guide、worksheet、module_specification、presentation_outline、assessment_link、practical_assessment_link，也可用原本的模板檔名。generated 沿用模板，extended 附加段落，custom 完整取代並須以一級標題開頭。file 與 content 二選一。直接填字串等於 custom。

Use the document roles above or their template filenames. Generated uses the template, extended appends Markdown, and custom replaces the document starting with a level-one heading. Supply either file or content for custom and extended documents. A plain string means custom.

```json
{
  "documents": {
    "student_handbook": {"mode":"extended","file":"discussion.md"}
  },
  "assets": [
    {"type":"solution","source":"notes.txt","target":"notes.txt","editions":["instructor"]}
  ]
}
```

來源路徑相對於課程 JSON，建立後改在獨立課程的 inputs/ 維護。course_assets 放在 resources/shared/，模組 assets 放在 resources/模組代號/。每項明列 student 或 instructor，solution 僅限講師。copy 為 false 時不帶入檔案。請使用不含空白的相對路徑，勿使用符號連結。授權與二進位附件須人工檢查。

Source paths are relative to the specification. Maintain copies under inputs/ in the generated course. Shared and module resources use resources/shared/ and resources/MODULE_ID/ respectively. List each edition explicitly. Solutions are instructor-only. Set copy to false to omit the file. Use relative paths without spaces or symlinks. Review rights and binary content manually before sharing.

### 閱讀版匯出 · Reader exports

先建置並驗證網站，再於獨立課程內執行下列指令。可將 student 改為 instructor。安裝 export 選項可使用 DOCX、EPUB。所有格式都使用本機 Chromium。

Build and verify the site first. Run these commands in the standalone course, replacing student with instructor for the instructor edition. Install the export extra for DOCX and EPUB. All formats use local Chromium.

```sh
python -m pip install ".[export]"
python -m playwright install chromium
python coursebind.py export student pdf
python coursebind.py export student docx
python coursebind.py export student epub
```

閱讀版合併該版網站內文，保存在 dist/，不覆寫現有檔案。連結轉文字，未嵌入的圖片以替代文字呈現。附件、影片及簡報請使用網站版本。

Reader editions combine verified page content in dist/ without overwriting existing files. Links become text and non-embedded images use alt text. Use the website for attachments, media and slides.
