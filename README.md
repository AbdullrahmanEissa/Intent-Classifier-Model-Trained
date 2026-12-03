# Amazon SageMaker AI Domain, S3 Model Registry & ABAC Setup (`eu-north-1`)

End-to-end AWS CLI setup for provisioning a dedicated **S3 Model Registry**, an **Amazon SageMaker AI Domain**, **User Profiles** (`datascientist-profile` and `admin-profile`), and **Attribute-Based Access Control (ABAC)** for IAM users.

---

## 1. Set Environment & Discover Default VPC / Subnets
```bash
REGION="eu-north-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

VPC_ID=$(aws ec2 describe-vpcs \
  --filters Name=isDefault,Values=true \
  --query "Vpcs[0].VpcId" \
  --output text \
  --region $REGION)

SUBNET_IDS=$(aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=$VPC_ID \
  --query "Subnets[0:2].SubnetId" \
  --output text \
  --region $REGION)

echo "Account ID: $ACCOUNT_ID"
echo "VPC ID:     $VPC_ID"
echo "Subnets:    $SUBNET_IDS"
```

---

## 2. Create S3 Bucket (Model Registry)
```bash
REGION="eu-north-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET_NAME="sagemaker-model-registry-${ACCOUNT_ID}-${REGION}"
aws s3 mb "s3://${BUCKET_NAME}" --region "$REGION"
echo "Created: s3://${BUCKET_NAME}"
```

---

## 3. Create SageMaker Domain Execution Role (SageMaker + S3 Access)
```bash
cat <<'JSON' > trust.json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "://amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
JSON

aws iam create-role \
  --role-name SageMakerDomainExecutionRole \
  --assume-role-policy-document file://trust.json

aws iam attach-role-policy \
  --role-name SageMakerDomainExecutionRole \
  --policy-arn arn:aws:iam::aws:policy/AmazonSageMakerFullAccess

aws iam attach-role-policy \
  --role-name SageMakerDomainExecutionRole \
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

ROLE_ARN=$(aws iam get-role \
  --role-name SageMakerDomainExecutionRole \
  --query "Role.Arn" \
  --output text)

echo "Role ARN: $ROLE_ARN"
```

---

## 4. Create SageMaker Domain
```bash
DOMAIN_ID=$(aws sagemaker create-domain \
  --domain-name mlops-demo-domain \
  --auth-mode IAM \
  --default-user-settings "{\"ExecutionRole\": \"$ROLE_ARN\"}" \
  --subnet-ids $SUBNET_IDS \
  --vpc-id $VPC_ID \
  --app-network-access-type VpcOnly \
  --region $REGION \
  --query "DomainArn" \
  --output text | awk -F'/' '{print $NF}')

echo "Domain ID: $DOMAIN_ID"
```

Wait (~2–3 minutes) until status becomes `"InService"`:
```bash
aws sagemaker describe-domain \
  --domain-id $DOMAIN_ID \
  --region $REGION \
  --query "Status"
```

---

## 5. Create User Profiles (`datascientist` & `admin`)
```bash
aws sagemaker create-user-profile \
  --domain-id $DOMAIN_ID \
  --user-profile-name datascientist-profile \
  --tags Key=studio-user-id,Value=datascientist123 \
  --region $REGION

aws sagemaker create-user-profile \
  --domain-id $DOMAIN_ID \
  --user-profile-name admin-profile \
  --tags Key=studio-user-id,Value=admin123 \
  --region $REGION
```

---

## 6. Create IAM User & Attach ABAC Policy
```bash
aws iam create-user --user-name datascientist-iam-user

aws iam tag-user \
  --user-name datascientist-iam-user \
  --tags Key=studio-user-id,Value=datascientist123

cat <<'JSON' > sagemaker-abac.json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowSageMakerListing",
      "Effect": "Allow",
      "Action": [
        "sagemaker:ListDomains",
        "sagemaker:ListUserProfiles",
        "sagemaker:ListApps",
        "sagemaker:ListTags",
        "sagemaker:DescribeDomain",
        "sagemaker:DescribeUserProfile"
      ],
      "Resource": "*"
    },
    {
      "Sid": "AllowStudioLaunchMatchingTagOnly",
      "Effect": "Allow",
      "Action": [
        "sagemaker:CreatePresignedDomainUrl"
      ],
      "Resource": "arn:aws:sagemaker:*:*:user-profile/*",
      "Condition": {
        "StringEquals": {
          "sagemaker:ResourceTag/studio-user-id": "${aws:PrincipalTag/studio-user-id}"
        }
      }
    }
  ]
}
JSON

aws iam create-policy \
  --policy-name SageMakerABACPolicy \
  --policy-document file://sagemaker-abac.json

aws iam attach-user-policy \
  --user-name datascientist-iam-user \
  --policy-arn arn:aws:iam::${ACCOUNT_ID}:policy/SageMakerABACPolicy
```

---

## 7. Access & Verify Studio (`datascientist` Login)

### Option A: Console Sign-In (Incognito Window)
```bash
aws iam create-login-profile \
  --user-name datascientist-iam-user \
  --password 'DataSci@Pass123!' \
  --password-reset-required

echo "Sign-in URL: https://${ACCOUNT_ID}://"
```
- Launching **`datascientist-profile`** opens **SageMaker Studio** & **JupyterLab**.
- Launching **`admin-profile`** returns **`AccessDeniedException`**.

### Option B: Pre-Signed Studio URL
```bash
aws sagemaker create-presigned-domain-url \
  --domain-id $DOMAIN_ID \
  --user-profile-name datascientist-profile \
  --region $REGION
```

---

## 8. Cleanup & Delete All Resources
```bash
REGION="eu-north-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET_NAME="sagemaker-model-registry-({ACCOUNT_ID}-){REGION}"
DOMAIN_ID=(aws sagemaker list-domains --region REGION --query "Domains[?DomainName=='mlops-demo-domain'].DomainId" --output text)

for USER in datascientist-profile admin-profile; do
  for APP in (aws sagemaker list-apps --domain-id DOMAIN_ID --user-profile-name USER --region REGION --query "Apps[?Status!='Deleted'].[AppType,AppName]" --output text | tr '\t' ':'); do
    aws sagemaker delete-app --domain-id $DOMAIN_ID --user-profile-name USER --app-type {APP%%:*} --app-name ({APP#*:} --region )REGION
  done
done

sleep 30
aws sagemaker delete-user-profile --domain-id (DOMAIN_ID --user-profile-name datascientist-profile --region)REGION
aws sagemaker delete-user-profile --domain-id (DOMAIN_ID --user-profile-name admin-profile --region)REGION

aws sagemaker delete-domain \
  --domain-id $DOMAIN_ID \
  --retention-policy HomeEfsFileSystem=Delete \
  --region $REGION

aws s3 rb "s3://${BUCKET_NAME}" --force

aws iam delete-login-profile --user-name datascientist-iam-user 2>/dev/null || true
aws iam detach-user-policy --user-name datascientist-iam-user --policy-arn arn:aws:iam::${ACCOUNT_ID}:policy/SageMakerABACPolicy
aws iam delete-user --user-name datascientist-iam-user
aws iam delete-policy --policy-arn arn:aws:iam::${ACCOUNT_ID}:policy/SageMakerABACPolicy

aws iam detach-role-policy --role-name SageMakerDomainExecutionRole --policy-arn arn:aws:iam::aws:policy/AmazonSageMakerFullAccess
aws iam detach-role-policy --role-name SageMakerDomainExecutionRole --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
aws iam delete-role --role-name SageMakerDomainExecutionRole
```
