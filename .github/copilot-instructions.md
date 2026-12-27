# CourseBind

在含 coursebind.py 的工作區依 docs/CourseBind_Standard.md 操作。課程規劃、編寫、續作和審查共用 docs/ai_authoring/WORKFLOW.md。使用工作區的 Python 環境，保留人工修改。

Work from the directory containing coursebind.py. Follow docs/CourseBind_Standard.md and use docs/ai_authoring/WORKFLOW.md for planning, writing, handoff and review. Use the workspace Python environment and preserve manual edits.

規範工作區先執行 python coursebind.py baseline。獨立課程有 defaults/，依 AUTHORING.md 維護 course.json，依序執行 sync、check、slides、build、verify、preflight。分別核對學員版與講師版，在專案的 docs/VALIDATION.md 或獨立課程的 VALIDATION.md 記錄驗證結果和未完成事項。未經授權不發布。

Run `python coursebind.py baseline` in the project workspace. In standalone courses with defaults/, maintain course.json using AUTHORING.md. Run sync, check, slides, build, verify and preflight in order. Check both editions separately. Record results and pending items in docs/VALIDATION.md for the project or VALIDATION.md for a standalone course. Do not publish without authorization.
