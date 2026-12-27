# 範例導覽 · Examples

| 範例 / Example | 輸入 / Input | 適用情境 / Use case |
|---|---|---|
| 天氣紀錄 / Weather | [多語閱讀 / Multilingual reading](reading/course.json) | 討論、附件與彈性評量 / Discussion, attachments and flexible quizzes |
| 起始範本 / Starter | [需求 / Brief](starter/course_request.json) · [單一模組 / One module](starter/course.json) | 複製後編寫自己的課程 / Copy to start a course |
| OPS 收貨核對 / Receiving | [兩個模組 / Two modules](OPS.json) | 第一次建立課程、檢查環境 / First build and environment check |
| GAI 生成式 AI 基礎 / Generative AI | [需求 / Brief](GAI/course_request.json) · [完整課程 / Full course](GAI/course.json) | 比較講師、學員與簡報的內容 / Compare both editions and slides |

在專案根目錄執行 `python examples/demo/build.py`，開啟 `dist/demo/index.html`。也能依照 [README](../README.md) 的 create 流程將來源改為 examples/GAI/course.json，目的地改為 courses/GAI。

Run `python examples/demo/build.py` from the project root and open `dist/demo/index.html`. To make an editable course, follow the README instructions for create with examples/GAI/course.json as the input and courses/GAI as the destination.

## 先試一題 · Try a question

活動紀錄只寫著「讀書會，週日，限 20 人」。AI 草稿寫「週日下午有 20 個空位，提供茶點」。你會保留哪些內容？從 GAI-101 的手冊開始，完成工作表再對照講師指南。

The event record says “Sunday book club, capacity 20.” A generated draft promises 20 available seats on Sunday afternoon and refreshments. What can you keep? Start with the GAI-101 handbook, complete the worksheet and compare it with the instructor guide.

| 模組 / Module | 兩小時課程 / Two-hour lesson | 練習產物 / Deliverable |
|---|---|---|
| GAI-101 | 生成式 AI 能做什麼<br>Generative AI basics | 主張對照表<br>Claim table |
| GAI-102 | 語言模型如何接續文字<br>How language models predict text | 機率表與公告決策<br>Probability table and venue decision |
| GAI-103 | 寫出可驗收的提示詞<br>Prompt design | 提示詞與測試輸出<br>Prompt and test row |
| GAI-201 | 把草稿交給下一位同事<br>Designing a review workflow | 交接紀錄<br>Handoff log |
| GAI-202 | 逐項核對雙語公告<br>Verifying bilingual output | 席次核算與雙語修訂<br>Seat calculation and bilingual revision |
| GAI-203 | 負責任地使用活動資料<br>Responsible data use | 公開版本和排除理由<br>Public copy and reasons for exclusions |

每課可用 15 分鐘引導、25 分鐘示範、40 分鐘小組練習、25 分鐘互評和 15 分鐘測驗。這是示範用配時。所有活動卡、機率和回覆均為合成資料，無須登入任何模型。最後一課的可公開欄位為本案例的假設。

A suggested two-hour session includes 15 minutes of orientation, 25 minutes of demonstration, 40 minutes of group work, 25 minutes of peer review and a 15-minute quiz. All cards, probabilities and replies are synthetic. No model login is needed. The last lesson uses a fictional list of fields allowed for publication.

## 參考資料 · References

- 語言模型與詞元採用 [Google Machine Learning Crash Course](https://developers.google.com/machine-learning/crash-course/llm) 的概念。<br>
  Language models and tokens draw on the Google Machine Learning Crash Course.
- 提示詞設計參考 [Google 提示設計策略](https://ai.google.dev/gemini-api/docs/prompting-strategies)。<br>
  Prompt examples draw on Google’s prompt design guidance.
- 輸出核對及資料風險參考 [NIST AI 600-1](https://doi.org/10.6028/NIST.AI.600-1)。<br>
  Verification and data risk discussions refer to NIST AI 600-1.

[展示首頁截圖 / Demo](../docs/screenshots/demo.png) · [學員頁面 / Student](../docs/screenshots/student.png) · [講師頁面 / Instructor](../docs/screenshots/instructor.png)
