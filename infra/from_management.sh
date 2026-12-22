#!/bin/bash
# Runs originals.sh inside the account of this project, from CloudShell in the management account.
#   bash from_management.sh your@email
# It finds the account by its name and enters it with the role that AWS made with it. Nothing is
# created in the management account.
set -euo pipefail

email=${1:?write your email after the name of the script}
name=public-tender-agents role=OrganizationAccountAccessRole
account=$(aws organizations list-accounts --output text \
  --query "Accounts[?Name=='$name' && Status=='ACTIVE'].Id")
if [[ ! $account =~ ^[0-9]{12}$ ]]; then
  echo "There is not exactly one active account called $name. These are the ones there are:" >&2
  aws organizations list-accounts --query 'Accounts[].[Id,Name,Status]' --output table >&2
  exit 1
fi
echo "Entering $name, account $account"
entry=$(aws sts assume-role --role-arn "arn:aws:iam::$account:role/$role" \
  --role-session-name originals --output text \
  --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]')
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$entry"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
bash "$(dirname "$0")/originals.sh" "$email"
