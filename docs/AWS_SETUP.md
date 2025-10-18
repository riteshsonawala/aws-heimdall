# AWS Setup Guide

This guide covers the AWS configuration required for AWS Heimdall to manage your accounts.

## Overview

AWS Heimdall requires:
1. **Management Account Credentials**: For AWS Organizations access
2. **Cross-Account Roles**: In each managed account for performing actions

## Architecture

```
Management Account (Heimdall runs here)
├── AWS Organizations API access
├── Can assume roles in target accounts
└── Cost Explorer access (optional)

Target Account 1
├── HeimdallCrossAccountRole (trust management account)
└── Permissions for Heimdall actions

Target Account 2
├── HeimdallCrossAccountRole (trust management account)
└── Permissions for Heimdall actions

...
```

## Setup Steps

### 1. Management Account Setup

#### Option A: IAM Role for EC2/ECS (Recommended)

If running on AWS infrastructure:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "organizations:DescribeAccount",
        "organizations:DescribeOrganization",
        "organizations:ListAccounts",
        "organizations:ListParents",
        "organizations:ListTagsForResource",
        "organizations:TagResource",
        "sts:AssumeRole"
      ],
      "Resource": "*"
    }
  ]
}
```

#### Option B: IAM User (Development/Testing)

Create an IAM user with the above permissions and configure credentials:

```bash
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_DEFAULT_REGION=us-east-1
```

### 2. Cross-Account Role Setup

#### CloudFormation Template

Create this role in **each target account**:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: 'Heimdall Cross-Account Role'

Parameters:
  ManagementAccountId:
    Type: String
    Description: AWS Account ID of the management account
    AllowedPattern: '[0-9]{12}'

Resources:
  HeimdallCrossAccountRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: HeimdallCrossAccountRole
      Description: Role for AWS Heimdall to manage this account
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub 'arn:aws:iam::${ManagementAccountId}:root'
            Action: 'sts:AssumeRole'
            Condition:
              StringEquals:
                'sts:ExternalId': 'heimdall-cross-account'
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/ReadOnlyAccess
      Policies:
        - PolicyName: HeimdallAdditionalPermissions
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              # Tagging permissions
              - Effect: Allow
                Action:
                  - 'tag:GetResources'
                  - 'tag:TagResources'
                  - 'tag:UntagResources'
                Resource: '*'
              # Cost Explorer permissions
              - Effect: Allow
                Action:
                  - 'ce:GetCostAndUsage'
                  - 'ce:GetCostForecast'
                Resource: '*'

Outputs:
  RoleArn:
    Description: ARN of the Heimdall cross-account role
    Value: !GetAtt HeimdallCrossAccountRole.Arn
    Export:
      Name: HeimdallCrossAccountRoleArn
```

#### Deploy Using CloudFormation

```bash
# Deploy to a single account (must be logged into target account)
aws cloudformation create-stack \
  --stack-name heimdall-cross-account-role \
  --template-body file://heimdall-role.yaml \
  --parameters ParameterKey=ManagementAccountId,ParameterValue=999999999999 \
  --capabilities CAPABILITY_NAMED_IAM

# Check deployment status
aws cloudformation describe-stacks \
  --stack-name heimdall-cross-account-role \
  --query 'Stacks[0].StackStatus'
```

#### Deploy to All Accounts Using StackSets

For Organizations with many accounts:

```bash
# Create stack set in management account
aws cloudformation create-stack-set \
  --stack-set-name heimdall-cross-account-role \
  --template-body file://heimdall-role.yaml \
  --parameters ParameterKey=ManagementAccountId,ParameterValue=999999999999 \
  --capabilities CAPABILITY_NAMED_IAM

# Deploy to all accounts in organization
aws cloudformation create-stack-instances \
  --stack-set-name heimdall-cross-account-role \
  --deployment-targets OrganizationalUnitIds=ou-xxxx-xxxxxxxx \
  --regions us-east-1
```

### 3. Manual Role Creation (Alternative)

If you can't use CloudFormation:

1. **Create IAM Role**:
   - Name: `HeimdallCrossAccountRole`
   - Trust relationship: See below

2. **Trust Policy**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::999999999999:root"
      },
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringEquals": {
          "sts:ExternalId": "heimdall-cross-account"
        }
      }
    }
  ]
}
```

Replace `999999999999` with your management account ID.

3. **Attach Policies**:
   - `arn:aws:iam::aws:policy/ReadOnlyAccess`
   - Create custom policy for additional permissions (see below)

4. **Custom Policy**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "tag:GetResources",
        "tag:TagResources",
        "tag:UntagResources",
        "ce:GetCostAndUsage",
        "ce:GetCostForecast"
      ],
      "Resource": "*"
    }
  ]
}
```

### 4. Testing Cross-Account Access

Test role assumption from the management account:

```bash
# Assume role in target account
aws sts assume-role \
  --role-arn arn:aws:iam::123456789012:role/HeimdallCrossAccountRole \
  --role-session-name test-session \
  --external-id heimdall-cross-account

# If successful, you'll get temporary credentials
```

### 5. Configure Heimdall

Update your `.env` file:

```env
AWS_ASSUME_ROLE_NAME=HeimdallCrossAccountRole
AWS_SESSION_DURATION=3600
AWS_DEFAULT_REGION=us-east-1
```

### 6. Register Accounts in Heimdall

For each account you want to manage:

```bash
curl -X POST http://localhost:8000/api/v1/accounts/ \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_id": "123456789012",
    "account_name": "production-account",
    "owner_team": "platform",
    "environment": "prod",
    "assume_role_arn": "arn:aws:iam::123456789012:role/HeimdallCrossAccountRole"
  }'
```

## Permissions Breakdown

### Required for Each Action

| Action | Required Permissions |
|--------|---------------------|
| `list_resources` | `ec2:Describe*`, `s3:ListBuckets`, `rds:Describe*` |
| `apply_tags` | `organizations:TagResource` (in management account) |
| `get_cost_data` | `ce:GetCostAndUsage` |

### Minimum Permissions (Read-Only)

For read-only operations:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*",
        "s3:List*",
        "s3:Get*",
        "rds:Describe*",
        "lambda:List*",
        "dynamodb:List*",
        "ce:Get*"
      ],
      "Resource": "*"
    }
  ]
}
```

### Extended Permissions (Management)

For write operations (future):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:*",
        "s3:*",
        "rds:*",
        "iam:*",
        "tag:*"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": ["us-east-1", "us-west-2"]
        }
      }
    }
  ]
}
```

## Security Best Practices

1. **Use External ID**: Always use the external ID condition in trust policies
2. **Least Privilege**: Only grant permissions needed for your use cases
3. **MFA**: Consider requiring MFA for role assumption
4. **CloudTrail**: Enable CloudTrail in all accounts to audit Heimdall actions
5. **Session Duration**: Use short session durations (1 hour default)
6. **Regular Audits**: Review CloudTrail logs regularly

## Troubleshooting

### "Access Denied" when assuming role

Check:
1. Trust policy includes your management account ID
2. External ID matches configuration
3. Role name matches `AWS_ASSUME_ROLE_NAME`

### "Role not found"

- Verify role exists: `aws iam get-role --role-name HeimdallCrossAccountRole`
- Check you're in the correct account

### Cost Explorer not working

- Enable Cost Explorer in the AWS Console first
- Wait 24 hours for data to populate
- Ensure IAM permissions include `ce:GetCostAndUsage`

## Multi-Region Considerations

If you need to manage resources across regions:

1. Heimdall will use `AWS_DEFAULT_REGION` for API calls
2. For regional resources (EC2, RDS), iterate through regions
3. Update action implementations to accept `region` parameter

Example:

```python
# In action execute method
regions = self.parameters.get('regions', ['us-east-1'])
for region in regions:
    client = aws_client_service.get_cross_account_client(
        'ec2',
        self.aws_account_id,
        region=region
    )
```

## Cost Considerations

- Role assumptions are free
- API calls follow standard AWS pricing
- Cost Explorer API: ~$0.01 per request
- Monitor your AWS Organizations API usage

## Next Steps

1. Deploy cross-account roles to all target accounts
2. Register accounts in Heimdall
3. Test basic actions (list resources)
4. Enable CloudTrail monitoring
5. Set up alerts for failed role assumptions