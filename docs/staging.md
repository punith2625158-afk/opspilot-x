# OpsPilot private staging

Pull requests run the release build and dependency audit without access to deployment credentials. The workflow resolves a base image digest and locks installed Python package versions, then builds and tests that exact context. Download the SHA-256-checked context from the Actions run. It does not contain Angular, Java, MySQL, a database or secrets. Railway rebuilds from the locked source context; it does not transfer the already-built image. The audit covers Python packages, not every package in the base OS.

## Configure once

- Use a dedicated, existing Railway sandbox service in a staging environment, with no public domain or TCP proxy. Keep the service root at the directory containing the Dockerfile and leave GitHub auto-deploy disconnected on this service. Use synthetic data only. Leave storage ephemeral until persistence is explicitly needed.
- On the Railway service, set `OPS_TOKEN` to a random secret of at least 32 characters. Never put it in GitHub source or send it in chat. The container honors Railway's `PORT` and Railway checks `/api/ready` before making a new deployment active. Readiness requires the token and a usable SQLite connection.
- In GitHub, protect the `staging` environment: select only the `main` branch and require an authorized reviewer. Put `RAILWAY_STAGING_TOKEN` in that environment's secrets, using a project token scoped to the staging environment. Set its environment variables `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID` and `RAILWAY_SERVICE_ID` to the dedicated target IDs. Do not use a production token or target.

## Run and verify

After merging, open **Actions → OpsPilot staging release → Run workflow** on `main`. Leave **Deploy** off to validate and package only. Turn it on only for a staging release. Failed tests or audit prevent the deploy step. The deploy job waits for the exact Railway deployment ID to reach `SUCCESS` after Railway's readiness check. A failed deployment or a verification timeout fails the GitHub job. Use Railway private networking to check `/api/ready` and an authenticated request without exposing a public endpoint. If activation or the private check fails, use the last known good deployment in Railway and inspect logs before retrying.

References: [GitHub deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [Railway CLI deployments](https://docs.railway.com/cli/up), [Railway readiness checks](https://docs.railway.com/deployments/healthchecks).
