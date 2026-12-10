# Architecture decisions and release gates

ADR-001: Python owns incident state until a transactional MySQL migration is verified. Java is a gateway, not a second incident writer. Angular is the intended client. SQLite remains the executable reference implementation.

ADR-002: Remediation is sandbox-only. Explicit approval, allowlist, minimum illustrative evidence score of 0.9 and transactional duplicate protection are mandatory. Failed simulations leave incidents open. No arbitrary commands or real infrastructure credentials are accepted.

ADR-003: Evidence scores are illustrative priors, not calibrated confidence. No causal inference or ML accuracy claim is supported yet.

Release gates: compile Java and Angular; integration tests against MySQL; browser end-to-end tests; role and tenant authorization; dependency and security audit; measured load tests; verified deployment. Do not label production ready until these pass.
