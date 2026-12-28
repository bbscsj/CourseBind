# 發行流程 · Releasing

## GitHub Release

同步更新 `pyproject.toml`、`coursebind.py`、`tooling/bundle.json`、`README.md` 與 `docs/Start_Here.html` 的發行版本。確認 `python coursebind.py baseline`、`python coursebind.py test`、`python -m build` 和 `python -m twine check dist/*` 通過。將提交推送到 `main` 後，再建立並推送同版本標籤。推送標籤會觸發發行工作流程：測試、建置 wheel、原始碼發行包及合成示範 ZIP，通過後建立 GitHub Release。請先確認遠端沒有同名標籤或 Release。

Keep the release version in `pyproject.toml`, `coursebind.py`, `tooling/bundle.json`, `README.md` and `docs/Start_Here.html` in sync. Run `python coursebind.py baseline`, `python coursebind.py test`, `python -m build` and `python -m twine check dist/*`. Push the release commit to `main`, then create and push a matching tag. The tag workflow runs the tests, builds the wheel, source distribution and synthetic demo ZIP, and creates a GitHub Release when those checks pass. Confirm the remote tag and release do not already exist.

## 下載與驗證 · Downloads and verification

Release 附上 wheel、tar.gz 與合成示範 ZIP。下載 wheel 後可用 `python -m pip install <wheel檔名>` 安裝。若標籤工作失敗，先檢查 Actions 紀錄及是否已有同名 Release，再決定如何重試。

The release includes a wheel, a source distribution and a synthetic demo ZIP. Install the downloaded wheel with `python -m pip install <wheel-filename>`. If the tag workflow fails, inspect the Actions log and check for an existing release before retrying.
