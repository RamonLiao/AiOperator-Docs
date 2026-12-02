#!/usr/bin/env bash
# 文件站上 S3：本機產 site-publish/ → scp 到跳板機 → 跳板機用其 IAM role 上傳 S3 → 刷新 CloudFront /<PREFIX>*
# 用法：bash build-spec/deploy-docs-s3.sh
# 只動 S3 的 <PREFIX>.html 與 <PREFIX>/ 前綴；同桶其他檔案不碰。
# 部署目標不放在這個公開 repo：從設定檔讀（預設 ../AWS/EC2-AiPserver/docs-deploy.conf，可用 DOCS_DEPLOY_CONF 指定），
# 需定義 DEPLOY_HOST、DEPLOY_KEY、BUCKET、DIST_ID、SITE_URL，可選 PREFIX（預設 documents）。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DOCS="$(dirname "$HERE")"
CONF="${DOCS_DEPLOY_CONF:-$(dirname "$DOCS")/AWS/EC2-AiPserver/docs-deploy.conf}"
[ -f "$CONF" ] || { echo "找不到部署設定檔：$CONF" >&2; exit 1; }
# shellcheck disable=SC1090
source "$CONF"
: "${DEPLOY_HOST:?} ${DEPLOY_KEY:?} ${BUCKET:?} ${DIST_ID:?} ${SITE_URL:?}"
PREFIX="${PREFIX:-documents}"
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
python3 build_site.py --publish "$PREFIX"
TGZ="$(mktemp -d)/docs.tgz"
COPYFILE_DISABLE=1 tar --no-xattrs -C "$DOCS/site-publish" -czf "$TGZ" "$PREFIX" "$PREFIX.html"
echo "→ 上傳 $(du -h "$TGZ" | cut -f1) 到測試機"
scp "${SSH_OPTS[@]}" "$TGZ" "$HOST:contractor-spec-publish.tgz" </dev/null

ssh -tt "${SSH_OPTS[@]}" "$HOST" "set -euo pipefail
cd ~ && rm -rf contractor-spec-publish && mkdir contractor-spec-publish
tar -C contractor-spec-publish -xzf contractor-spec-publish.tgz
cd contractor-spec-publish
# 非 HTML：短快取（檔名沒有 hash，5 分鐘後會拿到新版）；--delete 只作用在 documents/ 前綴內
aws s3 sync $PREFIX/ s3://$BUCKET/$PREFIX/ --delete --region ap-northeast-1 --exclude '*.html' --cache-control 'public,max-age=300' --only-show-errors
# HTML：不快取
aws s3 sync $PREFIX/ s3://$BUCKET/$PREFIX/ --region ap-northeast-1 --exclude '*' --include '*.html' --cache-control 'no-cache,no-store,must-revalidate' --only-show-errors
aws s3 cp $PREFIX.html s3://$BUCKET/$PREFIX.html --region ap-northeast-1 --cache-control 'no-cache,no-store,must-revalidate' --only-show-errors
aws cloudfront create-invalidation --distribution-id $DIST_ID --paths '/$PREFIX.html' '/$PREFIX/*' --query Invalidation.Id --output text
echo '上傳完成'" </dev/null | tr -d '\r'

"${GIT[@]}" tag -f "$TAG" "$HEAD_SHA" >/dev/null
"${GIT[@]}" push -q origin "refs/tags/$TAG" </dev/null || echo "（tag $TAG 已建在本機，推上 origin 失敗：git -C \"$DOCS\" push origin $TAG）" >&2
echo "→ $SITE_URL/$PREFIX.html（$TAG ＝ ${HEAD_SHA:0:7}）"
