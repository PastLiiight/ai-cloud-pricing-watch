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

## Quickstart: Production Multi-Branch n8n Template (15 Nodes + 4 Sticky Notes)

1. Open your n8n instance and import `n8n-pricing-diff-alert.json` (**Workflows -> Import from File**).
2. The upgraded v2 Pro workflow includes **15 functional nodes + 4 color-coded Sticky Notes**:
   - **Dual Triggers**: Daily `08:00 UTC` schedule + 1-click **Manual Test Run**.
   - **Centralized `Workflow Config` Node**: Configure tracked vendor slugs (`vendors_csv`), escalation threshold (`min_critical_pct`, default `15%`), and channel toggles with zero hardcoded secrets.
   - **Resilient Apify Fetch + 3-Tier Triage**: Retries `zhengheee/saas-ai-pricing-diff` up to 3 times (`60s` timeout), deduplicates by `vendor + plan + diff_hash`, and routes via Switch into `CRITICAL` (free-tier removal, limit tightening, or `>=15%` hike), `NOTABLE`, and `NO_CHANGE`.
   - **Multi-Channel Fan-Out & Error Safety**: Parallel **Slack Block Kit** + **Discord (`<=2000` char compliant)** critical alerts, **Google Sheets** historical pricing ledger (`PricingLedger`), silent archival, and an independent **Error Trigger** incident alert branch.
3. Attach your **HTTP Header Auth** credential (`Authorization: Bearer <APIFY_API_TOKEN>`) in **Fetch Apify Pricing Diff**, connect your **Slack** and **Google Sheets** credentials, and set env vars `DISCORD_WEBHOOK_URL`, `ERROR_WEBHOOK_URL`, `SLACK_CHANNEL_ID`, and `PRICING_LEDGER_SHEET_ID`.
4. Click **Manual Test Run** to verify routing, then toggle **Active**.

## Hosted Apify Actor vs. Private Watchlist ($199/mo)

| Tier | Best For | Link |
| --- | --- | --- |
| **Apify Store (Pay-Per-Event)** | Self-serve API, scheduled runs, n8n/Make/Zapier pipelines on the 25+ public vendor index with zero proxy cost | [apify.com/zhengheee/saas-ai-pricing-diff](https://apify.com/zhengheee/saas-ai-pricing-diff) |
| **Private Competitor Watchlist ($199/mo)** | Product, FinOps, and competitive-intel teams tracking 20–100 private competitors, pricing pages, and Terms-of-Service diffs with daily Slack/Email/Webhook briefings and raw evidence archives | [pastlight.dev](https://pastlight.dev/) |

## License

MIT — see [LICENSE](./LICENSE).
