#!/usr/bin/env bash
# 文件站上 S3：本機產 site-publish/ → scp 到跳板機 → 跳板機用其 IAM role 上傳 S3 → 刷新 CloudFront /<PREFIX>*
# 用法：bash build-spec/deploy-docs-s3.sh
#       DRYRUN=1 bash build-spec/deploy-docs-s3.sh   # 預演：aws s3 帶 --dryrun、不刷 CloudFront、不打 tag
#       正式與預演都會先跑 build.py 重產 repo 根的 PDF／Word（需要 python3 3.12+、pandoc、Chrome、pdfinfo）
#       DOCS_MAX_DELETE=<N> bash build-spec/deploy-docs-s3.sh   # 允許刪除 S3 上最多 N 個本次沒有的 HTML（預設 0）；非 HTML 的刪除只列出、不設門檻
# 建議流程：先 DRYRUN=1 看「會刪除」清單 → 確認無誤後以 DOCS_MAX_DELETE=<清單數量> 正式跑。
# DRYRUN 只接受 1（預演）或不設／0（正式），其他值直接中止。
# DOCS_FIRST_DEPLOY=1：只用在新前綴第一次部署（線上列不出任何檔案時才放行）；平常列不出線上檔案一律中止。只接受空／0／1。
# 只動 S3 的 <PREFIX>.html 與 <PREFIX>/ 前綴；同桶其他檔案不碰。
# 部署目標不放在這個公開 repo：從設定檔讀（預設 ../AWS/EC2-AiPserver/docs-deploy.conf，可用 DOCS_DEPLOY_CONF 指定），
# 需定義 DEPLOY_HOST、DEPLOY_KEY、BUCKET、DIST_ID、SITE_URL，可選 PREFIX（預設 documents）。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DOCS="$(dirname "$HERE")"
CONF="${DOCS_DEPLOY_CONF:-$(dirname "$DOCS")/AWS/EC2-AiPserver/docs-deploy.conf}"
[ -f "$CONF" ] || { echo "找不到部署設定檔：$CONF" >&2; exit 1; }
# PREFIX 只能來自設定檔：先清掉環境裡同名的變數，免得 --delete 指到同桶別的前端
unset PREFIX
# shellcheck disable=SC1090
source "$CONF"
: "${DEPLOY_HOST:?} ${DEPLOY_KEY:?} ${BUCKET:?} ${DIST_ID:?} ${SITE_URL:?}"
PREFIX="${PREFIX:-documents}"
# 以下檢查都在任何 git／網路／建站動作之前。訊息裡緊接非 ASCII 的變數一律寫 ${X}：bash 3.2＋UTF-8 會把全形字吃進變數名
# PREFIX 會拼進 S3 路徑與 --delete 的範圍：只收 build_site.py 接受的小寫英數與 -（擋 /、.、..、空白、*、開頭 -、大寫、換行）
[[ "$PREFIX" =~ ^[a-z0-9][a-z0-9-]*$ ]] || { echo "PREFIX 格式不合法（只能小寫英數與 -，且以英數開頭）：'${PREFIX}'" >&2; exit 1; }
MIN_HTML="${DOCS_MIN_HTML:-10}"
[[ "$MIN_HTML" =~ ^[1-9][0-9]*$ ]] || { echo "DOCS_MIN_HTML 必須是正整數：'${MIN_HTML}'" >&2; exit 1; }
MAX_DELETE="${DOCS_MAX_DELETE:-0}"
[[ "$MAX_DELETE" =~ ^(0|[1-9][0-9]*)$ ]] || { echo "DOCS_MAX_DELETE 必須是非負整數：'${MAX_DELETE}'" >&2; exit 1; }
case "${DRYRUN:-}" in
  ""|0) DRY="" ;;
  1) DRY="--dryrun" ;;
  *) echo "DRYRUN 只能是 1（預演）或不設／0（正式）：'${DRYRUN}'，中止" >&2; exit 1 ;;
esac
case "${DOCS_FIRST_DEPLOY:-}" in
  ""|0) FIRST=0 ;;
  1) FIRST=1 ;;
  *) echo "DOCS_FIRST_DEPLOY 只能是 1 或不設／0：'${DOCS_FIRST_DEPLOY}'，中止" >&2; exit 1 ;;
esac
# build.py（PDF／Word）需要 Python 3.12 以上；沿用 PATH 上的 python3，版本不夠就在任何動作之前停下
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null \
  || { echo "python3 版本不足（需要 3.12 以上，build.py 產 PDF／Word 要用）：$(python3 --version 2>&1)，中止" >&2; exit 1; }
HOST="$DEPLOY_HOST"
KEY="$DEPLOY_KEY"
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15)

cd "$HERE"
# 站上內容要追得回 commit：工作區乾淨、HEAD 已推上 origin、版本號對得上 tag
GIT=(/usr/bin/git -C "$DOCS")   # /usr/local/bin/git 在這台壞掉
[ -z "$("${GIT[@]}" status --porcelain)" ] || { echo "工作區有未 commit 的改動，先 commit 再部署：" >&2; "${GIT[@]}" status -s >&2; exit 1; }
"${GIT[@]}" fetch -q origin
"${GIT[@]}" merge-base --is-ancestor HEAD origin/main || { echo "HEAD 還沒推上 origin/main，先 push 再部署" >&2; exit 1; }
VER="$(python3 -c 'import re,sys; m=re.search(r"class=\"meta\">[^<]*?(v[\d.]+)", open(sys.argv[1], encoding="utf-8").read()); print(m.group(1) if m else "")' "$DOCS/項目開發規格-承包商版.md")"
[ -n "$VER" ] || { echo "讀不到封面版本號（項目開發規格-承包商版.md 的 class=\"meta\"）" >&2; exit 1; }
TAG="docs-$VER"
HEAD_SHA="$("${GIT[@]}" rev-parse HEAD)"
if TAG_SHA="$("${GIT[@]}" rev-parse -q --verify "refs/tags/$TAG^{commit}")"; then
  [ "$TAG_SHA" = "$HEAD_SHA" ] || { echo "$TAG 已指向別的 commit（${TAG_SHA:0:7}）：內容有改就升封面版本號再部署" >&2; exit 1; }
fi
# 下載區的 PDF／Word 是未追蹤的產物：每次發版（含 DRYRUN）先從原稿重產，失敗就停（set -e），不發舊檔
# 先刪舊檔：build.py 沒寫出新檔時，上次留下的舊檔不能通過下面的檢查
SPEC_OUT=("$DOCS/項目開發規格-承包商版.pdf" "$DOCS/項目開發規格-承包商版.docx")
rm -f "${SPEC_OUT[@]}"
python3 build.py --version "$VER" </dev/null
for f in "${SPEC_OUT[@]}"; do
  [ -s "$f" ] || { echo "build.py 沒有產出 ${f}，中止" >&2; exit 1; }
  echo "→ $(basename "$f")：$(du -h "$f" | cut -f1 | tr -d ' ')"
done
python3 build_site.py --publish "$PREFIX"
# HTML 同步帶 --delete：本機產物不完整就會刪掉線上的頁，上傳前先確認入口頁與頁數
[ -s "$DOCS/site-publish/${PREFIX}.html" ] || { echo "本機產物缺入口頁或是空檔：site-publish/${PREFIX}.html，中止" >&2; exit 1; }
N_HTML="$(find "$DOCS/site-publish/$PREFIX" -type f -name '*.html' | wc -l | tr -d ' ')"
[ "$N_HTML" -ge "$MIN_HTML" ] || { echo "本機產物 site-publish/${PREFIX}/ 只有 ${N_HTML} 個 HTML（下限 MIN_HTML=${MIN_HTML}），中止以免 --delete 刪掉線上頁" >&2; exit 1; }
echo "→ 將同步 ${N_HTML} 個 HTML；S3 上 ${PREFIX}/ 內本機沒有的 HTML 會先在遠端列出，超過 DOCS_MAX_DELETE=${MAX_DELETE} 個就中止（非 HTML 的刪除只列出）${DRY:+（預演，不會真的刪）}"
TGZ="$(mktemp -d)/docs.tgz"
COPYFILE_DISABLE=1 tar --no-xattrs -C "$DOCS/site-publish" -czf "$TGZ" "$PREFIX" "$PREFIX.html"
# 遠端檔名每次不同：兩人同時部署不會互相覆蓋或 rm -rf 掉對方正在 sync 的檔
REMOTE_TGZ="contractor-spec-publish-$(date +%Y%m%d%H%M%S)-$$-${RANDOM}.tgz"
echo "→ 上傳 $(du -h "$TGZ" | cut -f1) 到測試機"
scp "${SSH_OPTS[@]}" "$TGZ" "$HOST:${REMOTE_TGZ}" </dev/null

# 這段雙引號字串：${X} 在本機展開；\$ 開頭的在遠端執行
ssh -tt "${SSH_OPTS[@]}" "$HOST" "set -euo pipefail
# 解壓到這次專用的 mktemp 目錄；結束時（成功或失敗）清掉該目錄與 tgz
RTGZ=\"\$HOME/${REMOTE_TGZ}\"
WORK=\$(mktemp -d)
trap 'rm -rf \"\$WORK\" \"\$RTGZ\"' EXIT
tar -C \"\$WORK\" -xzf \"\$RTGZ\"
cd \"\$WORK\"
# 解壓後的 HTML 數要等於本機算的 N_HTML，不等就不碰 S3
N_REMOTE=\$(find ${PREFIX} -type f -name '*.html' | wc -l)
[ \${N_REMOTE} -eq ${N_HTML} ] || { echo \"遠端解壓後 HTML 數 \${N_REMOTE} ≠ 本機 ${N_HTML}，中止\" >&2; exit 1; }
# 刪除前先列清單：線上有、這次沒有的檔＝下面兩個 sync 的 --delete 會刪的檔。HTML 受 DOCS_MAX_DELETE 管（超過就中止）；
# 非 HTML（downloads、assets 等）只列出、不設門檻。aws s3 ls 只讀不寫；
# 列不出線上檔案（任何非 0）一律中止。唯一例外：本機明確帶 DOCS_FIRST_DEPLOY=1 且「rc=1、stdout 與 stderr 都空」，
# 當成新前綴的第一次部署（推測：awscli 對空前綴回 1，未實測，所以要人明講）
LS_RC=0
aws s3 ls s3://${BUCKET}/${PREFIX}/ --recursive --region ap-northeast-1 > \"\$WORK/online.raw\" 2> \"\$WORK/online.err\" || LS_RC=\$?
if [ \${LS_RC} -ne 0 ]; then
  if [ ${FIRST} = 1 ] && [ \${LS_RC} -eq 1 ] && [ ! -s \"\$WORK/online.raw\" ] && [ ! -s \"\$WORK/online.err\" ]; then
    echo \"DOCS_FIRST_DEPLOY=1：線上 ${PREFIX}/ 列不出任何檔案，當成第一次部署\"
  else
    cat \"\$WORK/online.err\" >&2
    echo \"列不出線上現有檔案（rc=\${LS_RC}），無法確認會刪哪些頁，中止（S3 未變更）；確定是新前綴第一次部署才以 DOCS_FIRST_DEPLOY=1 重跑\" >&2; exit 1
  fi
fi
# 每一行都必須是「日期 時間 大小 key」：輸出格式一變就中止，免得清單被當成空的、跳過刪除確認
N_RAW=\$(wc -l < \"\$WORK/online.raw\" | tr -d ' ')
N_OK=\$(sed -nE '\#^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} +[0-9]+ .#p' \"\$WORK/online.raw\" | wc -l | tr -d ' ')
[ \${N_RAW} -eq \${N_OK} ] || { echo \"aws s3 ls 共 \${N_RAW} 行、只有 \${N_OK} 行看得懂，中止（S3 未變更）\" >&2; exit 1; }
# 每個 key 都必須在 ${PREFIX}/ 底下：不然下面取 key 的 sed 會靜默略過，清單變空、刪除確認失效
N_PFX=\$(sed -nE '\#^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} +[0-9]+ ${PREFIX}/.#p' \"\$WORK/online.raw\" | wc -l | tr -d ' ')
[ \${N_RAW} -eq \${N_PFX} ] || { echo \"aws s3 ls 共 \${N_RAW} 行、只有 \${N_PFX} 行的 key 在 ${PREFIX}/ 底下，中止（S3 未變更）\" >&2; exit 1; }
# 用 sed 去掉日期／時間／大小三欄取 key（含空白的 key 也完整）、只留 ${PREFIX}/ 底下的 .html；不用 grep（沒命中回 1 會被 pipefail 當失敗）
sed -nE 's#^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} +[0-9]+ ${PREFIX}/(.*[.]html)\$#\1#p' \"\$WORK/online.raw\" | LC_ALL=C sort > \"\$WORK/online.txt\"
(cd ${PREFIX} && find . -type f -name '*.html' | sed 's#^[.]/##') | LC_ALL=C sort > \"\$WORK/local.txt\"
LC_ALL=C comm -23 \"\$WORK/online.txt\" \"\$WORK/local.txt\" > \"\$WORK/delete.txt\"
N_DEL=\$(wc -l < \"\$WORK/delete.txt\" | tr -d ' ')
# 非 HTML 也算一份：key 不以 .html 結尾的（對應非 HTML sync 的 --exclude '*.html'）
sed -nE '/[.]html\$/d; s#^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} +[0-9]+ ${PREFIX}/(.*)\$#\1#p' \"\$WORK/online.raw\" | LC_ALL=C sort > \"\$WORK/online-other.txt\"
(cd ${PREFIX} && find . -type f ! -name '*.html' | sed 's#^[.]/##') | LC_ALL=C sort > \"\$WORK/local-other.txt\"
LC_ALL=C comm -23 \"\$WORK/online-other.txt\" \"\$WORK/local-other.txt\" > \"\$WORK/delete-other.txt\"
N_DEL_OTHER=\$(wc -l < \"\$WORK/delete-other.txt\" | tr -d ' ')
echo \"線上有、這次沒有的非 HTML：\${N_DEL_OTHER} 個（只列出，不計入 DOCS_MAX_DELETE）\"
sed 's#^#  會刪除（非 HTML）：${PREFIX}/#' \"\$WORK/delete-other.txt\"
echo \"線上有、這次沒有的 HTML：\${N_DEL} 個（DOCS_MAX_DELETE=${MAX_DELETE} 只管 HTML）\"
sed 's#^#  會刪除：${PREFIX}/#' \"\$WORK/delete.txt\"
if [ \${N_DEL} -gt ${MAX_DELETE} ]; then
  if [ -n '${DRY}' ]; then echo \"預演：正式部署要先確認清單無誤，再以 DOCS_MAX_DELETE=\${N_DEL} 重跑\"
  else echo \"要刪 \${N_DEL} 個 HTML，超過 DOCS_MAX_DELETE=${MAX_DELETE}，中止（S3 未變更）；確認清單無誤後以 DOCS_MAX_DELETE=\${N_DEL} 重跑\" >&2; exit 1; fi
fi
# 非 HTML：短快取（檔名沒有 hash，5 分鐘後會拿到新版）；--delete 只作用在 documents/ 前綴內
aws s3 sync ${PREFIX}/ s3://${BUCKET}/${PREFIX}/ --delete --region ap-northeast-1 --exclude '*.html' --cache-control 'public,max-age=300' --only-show-errors ${DRY}
# HTML：不快取；--delete 刪掉前綴內本機已不存在的 HTML（舊頁退場，數量已在上面確認）。依 AWS CLI 文件（未實測）：
# 被 filter 排除的檔不會被 --delete 刪除，所以這行只刪 ${PREFIX}/ 內的 *.html，非 HTML 與前綴外的檔不受影響
aws s3 sync ${PREFIX}/ s3://${BUCKET}/${PREFIX}/ --delete --region ap-northeast-1 --exclude '*' --include '*.html' --cache-control 'no-cache,no-store,must-revalidate' --only-show-errors ${DRY}
aws s3 cp ${PREFIX}.html s3://${BUCKET}/${PREFIX}.html --region ap-northeast-1 --cache-control 'no-cache,no-store,must-revalidate' --only-show-errors ${DRY}
if [ -n '${DRY}' ]; then echo '預演完成：S3 沒有變更，未刷新 CloudFront'; else
aws cloudfront create-invalidation --distribution-id ${DIST_ID} --paths '/${PREFIX}.html' '/${PREFIX}/*' --query Invalidation.Id --output text
echo '上傳完成'; fi" </dev/null | tr -d '\r'

if [ -n "$DRY" ]; then echo "→ 預演（DRYRUN=1）結束：S3、CloudFront、tag 都沒有實際變更"; exit 0; fi

"${GIT[@]}" tag -f "$TAG" "$HEAD_SHA" >/dev/null
"${GIT[@]}" push -q origin "refs/tags/$TAG" </dev/null || echo "（tag ${TAG} 已建在本機，推上 origin 失敗：git -C \"$DOCS\" push origin ${TAG}）" >&2
echo "→ ${SITE_URL}/${PREFIX}.html（${TAG} ＝ ${HEAD_SHA:0:7}）"
