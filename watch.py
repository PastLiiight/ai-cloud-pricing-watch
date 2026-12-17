from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

DEFAULT_ENDPOINT = os.environ.get("PASTLIGHT_RADAR_URL", "https://api.pastlight.dev/v1/radar/public")
APIFY_ACTOR_URL = "https://apify.com/zhengheee/saas-ai-pricing-diff"
PASTLIGHT_URL = "https://pastlight.dev/"

CATEGORY_MAP = {
    "openai": "ai_api",
    "anthropic": "ai_api",
    "mistral": "ai_api",
    "cohere": "ai_api",
    "groq": "ai_api",
    "together": "ai_api",
    "elevenlabs": "ai_api",
    "cloudflare": "cloud_infra",
    "vercel": "cloud_infra",
    "supabase": "cloud_infra",
    "neon": "cloud_infra",
    "render": "cloud_infra",
    "flyio": "cloud_infra",
    "digitalocean": "cloud_infra",
    "hetzner": "cloud_infra",
    "railway": "cloud_infra",
    "github": "devtools",
    "linear": "devtools",
    "sentry": "devtools",
    "shopify": "ecommerce",
    "stripe": "ecommerce",
    "paddle": "ecommerce",
    "klaviyo": "ecommerce",
    "zapier": "automation",
    "make": "automation",
    "n8n": "automation",
    "apify": "automation",
    "notion": "productivity",
    "figma": "productivity",
    "airtable": "productivity",
}


def fetch_snapshots(endpoint: str, timeout: float) -> list[dict]:
    req = urllib.request.Request(
        endpoint,
        headers={
            "Accept": "application/json",
            "User-Agent": "ai-cloud-pricing-watch/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status < 200 or resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status} from {endpoint}")
        payload = json.loads(resp.read().decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("pricing_snapshots"), list):
        raise ValueError("Invalid radar payload: missing pricing_snapshots list")
    return [row for row in payload["pricing_snapshots"] if isinstance(row, dict) and isinstance(row.get("target_key"), str)]


def load_state(state_path: pathlib.Path | None) -> dict[str, str]:
    if not state_path or not state_path.exists():
        return {}
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        return {str(k).lower(): str(v) for k, v in raw.items() if isinstance(v, str)}
    return {}


def save_state(state_path: pathlib.Path | None, records: list[dict]) -> None:
    if not state_path:
        return
    state_path.parent.mkdir(parents=True, exist_ok=True)
    mapping = {r["vendor_slug"]: r["snapshot_sha256"] for r in records if r["snapshot_sha256"]}
    state_path.write_text(json.dumps(mapping, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def normalize_records(
    snapshots: list[dict],
    prev_state: dict[str, str],
    vendor_filter: set[str],
    only_changed: bool,
) -> list[dict]:
    records: list[dict] = []
    for row in snapshots:
        slug = row["target_key"].strip().lower()
        if not slug:
            continue
        if vendor_filter and slug not in vendor_filter:
            continue
        sha = str(row.get("sha256") or "")
        upstream_changed = bool(row.get("changed"))
        prev_sha = prev_state.get(slug, "")
        local_changed = bool(prev_sha and sha and prev_sha != sha)
        changed = upstream_changed or local_changed
        if only_changed and not changed:
            continue
        records.append(
            {
                "vendor_slug": slug,
                "vendor_name": str(row.get("target_name") or slug),
                "category": CATEGORY_MAP.get(slug, "other"),
                "source_url": str(row.get("target_url") or ""),
                "observed_at_utc": str(row.get("checked_at") or ""),
                "changed_since_prev": changed,
                "upstream_changed": upstream_changed,
                "local_changed": local_changed,
                "prev_sha256": prev_sha,
                "snapshot_sha256": sha,
                "diff_excerpt": str(row.get("summary") or "").strip(),
            }
        )
    records.sort(key=lambda item: (not item["changed_since_prev"], item["category"], item["vendor_slug"]))
    return records


def escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def render_markdown(records: list[dict], endpoint: str) -> str:
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    latest_observed = max((r["observed_at_utc"] for r in records if r["observed_at_utc"]), default="n/a")
    changed_records = [r for r in records if r["changed_since_prev"]]

    lines = [
        "# AI, Cloud & SaaS Pricing Watch Matrix",
        "",
        f"- **Generated (UTC):** `{now_utc}`",
        f"- **Latest Upstream Snapshot (UTC):** `{latest_observed}`",
        f"- **Tracked Vendors:** `{len(records)}`",
        f"- **Changed Since Baseline:** `{len(changed_records)}`",
        f"- **Public Index Source:** `{endpoint}`",
        f"- **Hosted Apify Actor:** [{APIFY_ACTOR_URL}]({APIFY_ACTOR_URL})",
        f"- **Custom Private Watchlists ($199/mo):** [{PASTLIGHT_URL}]({PASTLIGHT_URL})",
        "",
        "## Vendor Matrix",
        "",
        "| Vendor | Category | Status | Observed (UTC) | SHA-256 | Pricing Page |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for r in records:
        status = "CHANGED" if r["changed_since_prev"] else "UNCHANGED"
        short_sha = r["snapshot_sha256"][:12] if r["snapshot_sha256"] else "-"
        url_cell = f"[pricing]({r['source_url']})" if r["source_url"] else "-"
        lines.append(
            f"| {escape_cell(r['vendor_name'])} (`{escape_cell(r['vendor_slug'])}`) "
            f"| `{escape_cell(r['category'])}` "
            f"| **{status}** "
            f"| `{escape_cell(r['observed_at_utc'] or '-')}` "
            f"| `{short_sha}` "
            f"| {url_cell} |"
        )

    lines.append("")
    lines.append("## Detected Pricing Diffs")
    lines.append("")

    if not changed_records:
        lines.append("No pricing page changes detected against the previous baseline.")
        lines.append("")
    else:
        for r in changed_records:
            lines.append(f"### {r['vendor_name']} (`{r['vendor_slug']}`)")
            lines.append("")
            lines.append(f"- **URL:** {r['source_url']}")
            lines.append(f"- **Observed (UTC):** `{r['observed_at_utc']}`")
            lines.append(f"- **SHA-256:** `{r['snapshot_sha256']}`")
            if r["local_changed"] and r["prev_sha256"]:
                lines.append(f"- **Previous Local SHA-256:** `{r['prev_sha256']}`")
            lines.append("")
            if r["diff_excerpt"]:
                lines.append("```diff")
                lines.append(r["diff_excerpt"])
                lines.append("```")
                lines.append("")

    return "\n".join(lines)


def post_webhook(webhook_url: str, changed_records: list[dict], timeout: float) -> None:
    if not webhook_url or not changed_records:
        return
    summary_lines = [f"Pricing diff detected for {len(changed_records)} vendor(s):"]
    for r in changed_records[:10]:
        summary_lines.append(f"- {r['vendor_name']} ({r['vendor_slug']}): {r['source_url']} [{r['observed_at_utc']}]")
    payload = {
        "text": "\n".join(summary_lines),
        "changed_count": len(changed_records),
        "vendors": changed_records,
    }
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "User-Agent": "ai-cloud-pricing-watch/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout):
        pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="watch.py")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--output", default="PRICING_MATRIX.md")
    parser.add_argument("--state", default="")
    parser.add_argument("--vendors", default="")
    parser.add_argument("--only-changed", action="store_true")
    parser.add_argument("--webhook", default=os.environ.get("ALERT_WEBHOOK_URL", ""))
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--fail-on-change", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    vendor_filter = {v.strip().lower() for v in args.vendors.split(",") if v.strip()}
    state_path = pathlib.Path(args.state) if args.state else None
    output_path = pathlib.Path(args.output)

    try:
        snapshots = fetch_snapshots(args.endpoint, args.timeout)
    except (urllib.error.URLError, TimeoutError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"error: failed to fetch pricing snapshots: {exc}", file=sys.stderr)
        return 1

    prev_state = load_state(state_path)
    records = normalize_records(snapshots, prev_state, vendor_filter, args.only_changed)
    changed_records = [r for r in records if r["changed_since_prev"]]

    markdown = render_markdown(records, args.endpoint)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")

    if state_path:
        all_records = normalize_records(snapshots, prev_state, vendor_filter, False)
        save_state(state_path, all_records)

    if args.webhook and changed_records:
        try:
            post_webhook(args.webhook, changed_records, args.timeout)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"error: webhook delivery failed: {exc}", file=sys.stderr)
            return 1

    if args.json:
        print(
            json.dumps(
                {
                    "ok": True,
                    "output": str(output_path),
                    "total": len(records),
                    "changed_count": len(changed_records),
                    "changed_vendors": [r["vendor_slug"] for r in changed_records],
                }
            )
        )
    else:
        changed_list = ", ".join(r["vendor_slug"] for r in changed_records) or "none"
        print(f"wrote {output_path} ({len(records)} vendors, {len(changed_records)} changed: {changed_list})")

    if args.fail_on_change and changed_records:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
