# AiOperator-Docs

AI 營運官的開發者文件原稿，產出 documents 網站（網站即標準版本）。

| 路徑 | 內容 |
|---|---|
| `入門/*.md` | 入門路線（每檔一頁，front matter 定分組與順序）。分組：開始、專屬頁項目、外部服務接入；舊版 kit 流程與專屬頁的差別見 `入門/舊版對照.md` |
| `項目開發規格-承包商版.md` | 參考手冊原稿（十五章＋附錄；網站每章一頁，另產 PDF／Word）。第二到第十四章仍是舊版 kit 平台內項目的規則，與入門路線衝突時以入門為準 |
| `項目開發規格-簡化版.md` | 架構總覽 |
| `規範/*.md` | kit 規範原稿（交件須知、CONVENTIONS、退件碼速查、CHANGELOG 等 9 份）；kit 內 `規範/` 是同步副本 |
| `schemas/` | JSON Schema 與範例 |
| `KIT_VERSION` | 本文件對照的 kit 版本；建站時下載區的 kit zip 必須是這一版 |
| `build-spec/` | 產生腳本與測試 |

## 建置

需要 pandoc、Python 3（測試另需 python3.13）、Chrome（產 PDF）。

```bash
export KIT_ZIP=/path/to/web66-skill-kit.zip     # 版本須等於 KIT_VERSION
python3 build-spec/build_site.py                # 網站 → site/
python3 build-spec/build.py --version v1.9      # PDF／docx／寄件 zip
bash build-spec/serve-site.sh                   # 本機預覽
cd build-spec && python3 -m unittest test_build_site test_onboarding_claims
```

kit 升版時：先確認 `入門/第一個項目.md` 仍符合新版 kit，再改 `KIT_VERSION`；`test_onboarding_claims` 會對該版 kit 核對教學裡的指令。

改 `規範/` 的流程：改原稿 → commit → 發版打 tag（`docs-vX.Y.Z`，部署腳本會自動打）→ 在平台 repo 跑 `python3.13 kit/scripts/sync_specs.py docs-vX.Y.Z`，同步副本並寫入 `kit/DOCS_VERSION`。kit 內的副本不要手改，kit 的 selftest 會擋。

部署：`bash build-spec/deploy-docs-s3.sh`，部署目標從 repo 外的設定檔讀（見腳本開頭）。

## 授權

文件（Markdown、`schemas/`、產出的網站／PDF／Word）採 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)：可轉載、改作，須標示出處。`build-spec/` 的腳本採 MIT。全文見 [LICENSE](LICENSE)。
