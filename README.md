# ai-cloud-pricing-watch

[![CI](https://github.com/PastLiiight/ai-cloud-pricing-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/PastLiiight/ai-cloud-pricing-watch/actions/workflows/ci.yml)
[![Daily Pricing Snapshot](https://github.com/PastLiiight/ai-cloud-pricing-watch/actions/workflows/daily-snapshot.yml/badge.svg)](https://github.com/PastLiiight/ai-cloud-pricing-watch/actions/workflows/daily-snapshot.yml)

Zero-dependency Python CLI and ready-to-import n8n workflow for monitoring public pricing page changes across major AI API, cloud infrastructure, e-commerce, and workflow automation vendors using deterministic SHA-256 baselines and line-level diffs.

Powered by the live Past Light Edge Index and the hosted Apify Actor:
- **Browse today's live 25-vendor table:** [LIVE-PRICING-INDEX.md](./LIVE-PRICING-INDEX.md) *(auto-refreshed daily via GitHub Actions)*
- **Run hosted on Apify Store:** [SaaS, Cloud & AI API Pricing Diff Monitor](https://apify.com/zhengheee/saas-ai-pricing-diff)
- **Need a private custom competitor watchlist ($199/mo)?** [Request a custom digest at pastlight.dev](https://pastlight.dev/)

## What Is Included

1. `watch.py` — Pure Python 3 standard-library script (zero `pip` installs) that fetches `https://api.pastlight.dev/v1/radar/public`, detects upstream and local SHA-256 pricing changes, generates `PRICING_MATRIX.md`, and optionally fires webhook alerts or returns exit code `2` in CI when a diff is detected.
2. `update_index.py` & `LIVE-PRICING-INDEX.md` — Daily auto-refreshed Markdown table of live SHA-256 baselines across all tracked vendors.
3. `n8n-pricing-diff-alert.json` — Drop-in n8n workflow template that runs `zhengheee/saas-ai-pricing-diff` on a 6-hour schedule, filters records where `changed_since_prev == true`, formats the unified diff excerpt, and posts an alert to Slack or any JSON webhook.

## Tracked Public Vendors (25 Live)

- **AI APIs:** OpenAI, Anthropic Claude, Groq, Together AI, ElevenLabs
- **Cloud & Infra:** Cloudflare, Vercel, Supabase, Fly.io, DigitalOcean, Hetzner, Railway, Render
- **E-Commerce & Billing:** Shopify, Stripe, Paddle, Klaviyo
- **Automation:** Apify, Zapier, n8n
- **DevTools & Productivity:** Linear, Sentry, Figma, Notion, Airtable

All checks observe publicly accessible `/pricing` marketing pages only.

## Quickstart: Python CLI (`watch.py`)

Requires Python 3.9+ with no third-party dependencies.

```bash
python watch.py
```

This fetches the live public index and writes `PRICING_MATRIX.md` in the current directory.

### Useful Flags

```bash
python watch.py --output PRICING_MATRIX.md --state .pricing-state.json
python watch.py --vendors openai,anthropic,cloudflare,vercel,supabase
python watch.py --only-changed --fail-on-change
python watch.py --webhook "$ALERT_WEBHOOK_URL" --json
```

| Flag | Default | Purpose |
| --- | --- | --- |
| `--endpoint` | `https://api.pastlight.dev/v1/radar/public` | Override public index URL (`PASTLIGHT_RADAR_URL`) |
| `--output` | `PRICING_MATRIX.md` | Output Markdown matrix file path |
| `--state` | *(disabled)* | Optional JSON file to track local SHA-256 deltas across runs |
| `--vendors` | *(all)* | Comma-separated vendor slugs to monitor |
| `--only-changed` | `false` | Emit only vendors with detected pricing changes |
| `--webhook` | `$ALERT_WEBHOOK_URL` | POST JSON/Slack alert payload when changes occur |
| `--fail-on-change` | `false` | Exit with code `2` when one or more vendors changed (for GitHub Actions/CI) |
| `--json` | `false` | Print compact JSON run summary to stdout |

## Quickstart: n8n Automated Alert Template

1. Open your n8n instance and import `n8n-pricing-diff-alert.json` (**Workflows -> Import from File**).
2. Configure two n8n environment variables:
   - `APIFY_API_TOKEN` — your Apify API token (used to call [`zhengheee/saas-ai-pricing-diff`](https://apify.com/zhengheee/saas-ai-pricing-diff))
   - `ALERT_WEBHOOK_URL` — your Slack Incoming Webhook, Discord bridge, or custom HTTP receiver
3. Optional: narrow the `vendors` array inside the **Run Apify SaaS & AI Pricing Diff Monitor** node (for example `["openai", "anthropic", "cloudflare", "stripe"]`).
4. Toggle the workflow **Active** to run every 6 hours and alert whenever `changed_since_prev == true`.

## Hosted Apify Actor vs. Private Watchlist ($199/mo)

| Tier | Best For | Link |
| --- | --- | --- |
| **Apify Store (Pay-Per-Event)** | Self-serve API, scheduled runs, n8n/Make/Zapier pipelines on the 25+ public vendor index with zero proxy cost | [apify.com/zhengheee/saas-ai-pricing-diff](https://apify.com/zhengheee/saas-ai-pricing-diff) |
| **Private Competitor Watchlist ($199/mo)** | Product, FinOps, and competitive-intel teams tracking 20–100 private competitors, pricing pages, and Terms-of-Service diffs with daily Slack/Email/Webhook briefings and raw evidence archives | [pastlight.dev](https://pastlight.dev/) |

## License

MIT — see [LICENSE](./LICENSE).
