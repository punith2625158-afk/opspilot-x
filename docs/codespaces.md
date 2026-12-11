# Private full-stack cloud demo

GitHub Codespaces is an on-demand development environment, not permanent public hosting.

1. In the repository choose **Code → Codespaces → Create codespace on main**. Select a 2-core machine if available and check included usage and billing settings first.
2. The dev container generates unique demo credentials in a gitignored .env, builds all five Compose services, and starts them on port 8080.
3. In the Ports panel confirm that 8080 is **Private**, then open its forwarded address.
4. In the browser IDE terminal run `python .devcontainer/operator_token.py` and paste the short-lived JWT into the Angular dashboard. Do not share the JWT or make the port public.
5. Use synthetic telemetry only. When finished, stop the codespace; delete disposable codespaces when no longer needed to reduce storage usage. Deleting a codespace deletes its demo data.

This configuration is not yet verified in an actual Codespace. If a build fails, inspect the setup logs. The normal Compose stack has separate GitHub Actions acceptance evidence.

The included Codespaces quota is finite. Check remaining compute, storage and budgets before use; do not enable paid overages to run this demo. No account, VM or Codespace is provisioned by committing these files.

For an always-on deployment, use a separately authorized VM with durable MySQL storage, private container networking, TLS, managed identity and independent security review.
