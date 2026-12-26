# AKS Production Troubleshooting Runbook

## ImagePullBackOff

Symptoms:
Kubernetes pod cannot download the requested container image.

Checks:
1. Verify image repository and tag.
2. Verify ACR repository contains the image.
3. Check AKS kubelet identity permissions.
4. Verify AcrPull role assignment.
5. Check Kubernetes pod events.

Commands:
kubectl describe pod POD_NAME -n production
kubectl get events -n production --sort-by=.lastTimestamp
az acr repository list --name ACR_NAME --output table

Resolution:
Correct the image repository or tag.
Verify the AKS identity has the required ACR pull permission.
Restart the deployment only after validating the fix.

## CrashLoopBackOff

Symptoms:
Container repeatedly starts and exits.

Checks:
1. Check current container logs.
2. Check previous container logs.
3. Validate environment variables.
4. Verify application configuration.
5. Check memory limits and startup probes.

Commands:
kubectl logs POD_NAME -n production
kubectl logs POD_NAME -n production --previous
kubectl describe pod POD_NAME -n production

Resolution:
Correct application configuration, dependency connectivity,
or resource settings based on the actual error.

## HTTP 503

Symptoms:
Application is deployed but requests fail with HTTP 503.

Checks:
1. Verify pod readiness.
2. Verify service endpoints.
3. Check readiness probes.
4. Validate ingress backend configuration.
5. Verify application and database connectivity.

Commands:
kubectl get pods -n production
kubectl get svc -n production
kubectl get endpoints -n production
kubectl describe ingress -n production

Resolution:
Restore healthy backend endpoints and verify the application
before returning traffic.