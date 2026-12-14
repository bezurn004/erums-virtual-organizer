# Spec: community use (later, not now)

- **Roadmap:** Phase 5 or later
- **Status:** Notes only

To consider before anything is shared or hosted:

- **Rules:** check that Vendetta's plugin and terms-of-service rules allow collecting and sharing market data. Ask the developers if unclear.
- **Privacy:** character names appear in events. Shared data should be anonymized or opt-in.
- **Trust:** shared price data can be wrong or deliberately faked. Weight data by reporter reputation and agreement between reporters.
- **Multi-user:** accounts, API keys for each plugin install, rate limits.
- **Hosting:** containers to AWS (e.g. ECS and RDS), defined in Terraform. The plugin would then need a way to reach a remote server without HTTPS, for example through a small local relay. This is a known open problem.
