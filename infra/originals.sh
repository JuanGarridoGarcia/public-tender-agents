#!/bin/bash
# Creates the private bucket that keeps the original files (D-023), a warning of cost, and a key
# that can only upload to that bucket for 7 days. Run it once in AWS CloudShell:
#   bash originals.sh your@email
# It can be run again: what exists is left as it was, and only a new key is made.
set -euo pipefail

email=${1:?write your email after the name of the script, for the warning of cost}
export AWS_DEFAULT_REGION=eu-north-1 AWS_PAGER=""
account=$(aws sts get-caller-identity --query Account --output text)
bucket=public-tender-agents-originals-$account
user=originals-uploader

read -r -p "This is the account $account. Is it the one of public-tender-agents? (yes/no) " answer
[ "$answer" = yes ] || { echo "Nothing was created."; exit 1; }

echo "1/4 Private bucket $bucket, in Stockholm"
aws s3api head-bucket --bucket "$bucket" > /dev/null 2>&1 ||
  aws s3api create-bucket --bucket "$bucket" \
    --create-bucket-configuration LocationConstraint=eu-north-1 > /dev/null
aws s3api put-public-access-block --bucket "$bucket" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
# If a file is ever written over, the previous one can be recovered for 30 days.
aws s3api put-bucket-versioning --bucket "$bucket" --versioning-configuration Status=Enabled

echo "2/4 Cut uploads are deleted after 7 days, and replaced files after 30"
aws s3api put-bucket-lifecycle-configuration --bucket "$bucket" --lifecycle-configuration '{
  "Rules": [{"ID": "clean", "Status": "Enabled", "Filter": {"Prefix": ""},
    "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7},
    "NoncurrentVersionExpiration": {"NoncurrentDays": 30}}]}'

echo "3/4 Email when the month passes, or is going to pass, 1 \$"
if ! aws budgets describe-budget --account-id "$account" --budget-name monthly > /dev/null 2>&1; then
  warning() {
    echo "{\"Notification\": {\"NotificationType\": \"$1\", \"ComparisonOperator\": \"GREATER_THAN\",
      \"Threshold\": 100, \"ThresholdType\": \"PERCENTAGE\"},
      \"Subscribers\": [{\"SubscriptionType\": \"EMAIL\", \"Address\": \"$email\"}]}"
  }
  aws budgets create-budget --account-id "$account" --budget '{"BudgetName": "monthly",
    "BudgetLimit": {"Amount": "1", "Unit": "USD"}, "TimeUnit": "MONTHLY", "BudgetType": "COST"}' \
    --notifications-with-subscribers "[$(warning ACTUAL), $(warning FORECASTED)]"
fi

echo "4/4 Key that can only upload to this bucket, for 7 days"
aws iam get-user --user-name "$user" > /dev/null 2>&1 ||
  aws iam create-user --user-name "$user" > /dev/null
end=$(date -u -d "+7 days" +%FT%TZ)
aws iam put-user-policy --user-name "$user" --policy-name upload --policy-document "{
  \"Version\": \"2012-10-17\", \"Statement\": [
    {\"Effect\": \"Allow\", \"Action\": [\"s3:PutObject\", \"s3:AbortMultipartUpload\"],
     \"Resource\": \"arn:aws:s3:::$bucket/*\",
     \"Condition\": {\"DateLessThan\": {\"aws:CurrentTime\": \"$end\"}}},
    {\"Effect\": \"Allow\", \"Action\": \"s3:ListBucket\", \"Resource\": \"arn:aws:s3:::$bucket\",
     \"Condition\": {\"DateLessThan\": {\"aws:CurrentTime\": \"$end\"}}}]}"
for old in $(aws iam list-access-keys --user-name "$user" \
  --query 'AccessKeyMetadata[].AccessKeyId' --output text); do
  aws iam delete-access-key --user-name "$user" --access-key-id "$old"
done
echo
echo "Done. Copy these three lines to the environment variables, and nowhere else:"
echo
aws iam create-access-key --user-name "$user" \
  --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text |
  { read -r id secret; echo "ORIGINALS_KEY_ID=$id"; echo "ORIGINALS_SECRET=$secret"; }
echo "ORIGINALS_BUCKET=$bucket"
echo
# The key does not stay on the screen, where it could be copied with the rest (E-014).
read -r -p "Press Enter when they are saved. The screen will be cleared. " _ || true
clear 2> /dev/null || true
echo "Ready. The key stops working on $end. It is safe to share this line."
