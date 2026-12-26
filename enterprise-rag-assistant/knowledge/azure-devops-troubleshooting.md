# Azure DevOps Pipeline Troubleshooting

## Pipeline Failure

Checks:
1. Identify the failed pipeline stage.
2. Inspect failed task logs.
3. Verify service connection permissions.
4. Check variable groups and secret availability.
5. Verify agent connectivity.
6. Validate YAML syntax.
7. Check artifact availability.

Commands:
az devops project list
az pipelines list
az pipelines runs list --top 10

Resolution:
Correct the failed task configuration.
Validate service connection authorization.
Verify secrets and variable references.
Rerun the pipeline after confirming the root cause.

## Terraform Apply Failure

Checks:
1. Inspect Terraform error output.
2. Verify backend connectivity.
3. Check state lock.
4. Validate Azure RBAC permissions.
5. Review Terraform plan.

Commands:
terraform init
terraform validate
terraform plan

Resolution:
Resolve backend, permission, or configuration issues.
Generate a fresh plan.
Apply only after reviewing the changes.