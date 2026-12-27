# 發行流程 · Releasing

## GitHub Release

更新 pyproject.toml 的版本，並確認測試與文件已完成。將提交推送到 main 後，建立同版本標籤，例如 v2.0.0。推送標籤會執行測試、建置 wheel、原始碼發行包及合成示範 ZIP，成功後建立 GitHub Release。已存在同名 Release 時工作會失敗，請先檢查現有發行紀錄。

Update the version in pyproject.toml and review tests and documentation. After pushing commits to main, create a matching tag such as v2.0.0. Pushing the tag runs tests, builds the wheel, source distribution and synthetic demo ZIP, then creates a GitHub Release. An existing release with the same tag causes the job to fail. Review the existing release before retrying.

## 下載與驗證 · Downloads and verification

Release 附上 wheel、tar.gz 與合成示範 ZIP。下載 wheel 後可用 `python -m pip install <wheel檔名>` 安裝。若標籤工作失敗，先檢查 Actions 紀錄及是否已有同名 Release，再決定如何重試。

The release includes a wheel, a source distribution and a synthetic demo ZIP. Install the downloaded wheel with `python -m pip install <wheel-filename>`. If the tag workflow fails, inspect the Actions log and check for an existing release before retrying.
