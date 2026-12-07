# AiOperator-Docs

AI 營運官的開發者文件原稿，產出 documents 網站（網站即標準版本）。

| 路徑 | 內容 |
|---|---|
| `入門/*.md` | 入門路線（每檔一頁，front matter 定分組與順序）。分組：開始、部署在平台、部署在外部 |
| `項目開發規格-承包商版.md` | 主文原稿（基本規則、第十五章、附錄 D／G；網站每章一頁，另產 PDF／Word） |
| `舊版kit/` | 已自網站移除的舊版 kit 原稿，不建站 |
| `規範/*.md` | kit 規範原稿（交件須知、CONVENTIONS、退件碼速查、CHANGELOG 等 9 份）；kit 內 `規範/` 是同步副本 |
| `schemas/` | 舊版 kit 的結構定義，不再上站 |
| `KIT_VERSION` | kit 規範同步用，建站不再讀 |
| `build-spec/` | 產生腳本與測試 |

## 建置

需要 pandoc、Python 3（測試另需 python3.13）、Chrome（產 PDF）。

```bash
python3 build-spec/build_site.py                # 網站 → site/
python3 build-spec/build.py --version v3.0.0     # PDF／docx／寄件 zip
bash build-spec/serve-site.sh                   # 本機預覽
cd build-spec && python3 -m unittest test_build_site
```

改 `規範/` 的流程：改原稿 → commit → 發版打 tag（`docs-vX.Y.Z`，部署腳本會自動打）→ 在平台 repo 跑 `python3.13 kit/scripts/sync_specs.py docs-vX.Y.Z`，同步副本並寫入 `kit/DOCS_VERSION`。kit 內的副本不要手改，kit 的 selftest 會擋。

部署：`bash build-spec/deploy-docs-s3.sh`，部署目標從 repo 外的設定檔讀（見腳本開頭）。

## 授權

文件（Markdown、`schemas/`、產出的網站／PDF／Word）採 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)：可轉載、改作，須標示出處。`build-spec/` 的腳本採 MIT。全文見 [LICENSE](LICENSE)。
