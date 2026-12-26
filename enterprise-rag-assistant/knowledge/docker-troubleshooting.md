# Docker Production Troubleshooting

## Container Exits Immediately

Checks:
1. Run docker ps -a.
2. Inspect container exit code.
3. Review container logs.
4. Inspect container entrypoint and command.
5. Verify environment variables.

Commands:
docker ps -a
docker logs CONTAINER_NAME
docker inspect CONTAINER_NAME
docker inspect --format '{{.State.ExitCode}}' CONTAINER_NAME

Resolution:
Correct the application startup command.
Validate required environment variables.
Rebuild the image if application code changed.
Deploy and verify container health.

## Container Health Check Failure

Checks:
1. Inspect Docker health status.
2. Review health check command.
3. Check application listening port.
4. Check application logs.
5. Verify endpoint response.

Commands:
docker inspect --format '{{json .State.Health}}' CONTAINER_NAME
docker logs CONTAINER_NAME
docker port CONTAINER_NAME

Resolution:
Correct the health check endpoint or application configuration.
Recreate the container and verify healthy status.