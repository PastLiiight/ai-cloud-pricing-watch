from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

DEFAULT_ENDPOINT = os.environ.get("PASTLIGHT_RADAR_URL", "https://api.pastlight.dev/v1/radar/public")
APIFY_ACTOR_URL = "https://apify.com/zhengheee/saas-ai-pricing-diff"
PASTLIGHT_URL = "https://pastlight.dev/"
USER_AGENT = "PastLight-Index/1.0"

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


def fetch_snapshots(endpoint: str, timeout: float, retries: int = 3, retry_delay: float = 2.0) -> list[dict]:
    last_exc: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(
            endpoint,
            headers={
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status < 200 or resp.status >= 300:
                    raise RuntimeError(f"HTTP {resp.status} from {endpoint}")
                payload = json.loads(resp.read().decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("pricing_snapshots"), list):
                raise ValueError("Invalid radar payload: missing pricing_snapshots list")
            return [row for row in payload["pricing_snapshots"] if isinstance(row, dict) and isinstance(row.get("target_key"), str)]
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            last_exc = exc
            if attempt + 1 < retries:
                time.sleep(retry_delay)
                continue
            raise
    raise RuntimeError(f"failed to fetch {endpoint}: {last_exc}")


def escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def normalize_snapshots(snapshots: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for item in snapshots:
        slug = item["target_key"].strip().lower()
        if not slug:
            continue
        rows.append(
            {
                "vendor_slug": slug,
                "vendor_name": str(item.get("target_name") or slug).strip(),
                "category": CATEGORY_MAP.get(slug, "other"),
                "source_url": str(item.get("target_url") or "").strip(),
                "checked_at": str(item.get("checked_at") or "").strip(),
                "sha256": str(item.get("sha256") or "").strip(),
                "changed": bool(item.get("changed")),
                "summary": str(item.get("summary") or "").strip(),
            }
        )
    rows.sort(key=lambda r: (not r["changed"], r["category"], r["vendor_slug"]))
    return rows


def render_live_index(rows: list[dict], endpoint: str) -> str:
    latest_checked = max((r["checked_at"] for r in rows if r["checked_at"]), default="n/a")
    changed_rows = [r for r in rows if r["changed"]]

    lines = [
        "# Live AI, Cloud & SaaS Pricing Index",
        "",
        "Auto-updated daily snapshot of public `/pricing` page SHA-256 baselines across major AI API, cloud infrastructure, developer tooling, e-commerce, and workflow automation vendors.",
        "",
        f"- **Tracked Public Vendors:** `{len(rows)}`",
        f"- **Changed Since Previous Baseline:** `{len(changed_rows)}`",
        f"- **Latest Upstream Snapshot (UTC):** `{latest_checked}`",
        f"- **Live Edge JSON Endpoint:** `{endpoint}`",
        f"- **Hosted Apify Actor (Pay-Per-Event API & n8n/Make/Zapier):** [apify.com/zhengheee/saas-ai-pricing-diff]({APIFY_ACTOR_URL})",
        f"- **Private Custom Competitor Watchlist ($199/mo):** [pastlight.dev]({PASTLIGHT_URL})",
        "",
        "## Vendor Snapshot Table",
        "",
        "| Vendor | Category | Status | Last Checked (UTC) | SHA-256 | Pricing Page |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for r in rows:
        status = "CHANGED" if r["changed"] else "UNCHANGED"
        sha_prefix = r["sha256"][:12] if r["sha256"] else "-"
        url_cell = f"[pricing]({r['source_url']})" if r["source_url"] else "-"
        lines.append(
            f"| {escape_cell(r['vendor_name'])} (`{escape_cell(r['vendor_slug'])}`) "
            f"| `{escape_cell(r['category'])}` "
            f"| **{status}** "
            f"| `{escape_cell(r['checked_at'] or '-')}` "
            f"| `{sha_prefix}` "
            f"| {url_cell} |"
        )

    lines.append("")
    lines.append("## Latest Detected Diffs")
    lines.append("")
    if not changed_rows:
        lines.append("No pricing page changes detected against the latest baseline.")
        lines.append("")
    else:
        for r in changed_rows:
            lines.append(f"### {r['vendor_name']} (`{r['vendor_slug']}`)")
            lines.append("")
            lines.append(f"- **Pricing Page:** {r['source_url']}")
            lines.append(f"- **Last Checked (UTC):** `{r['checked_at']}`")
            lines.append(f"- **SHA-256:** `{r['sha256']}`")
            lines.append("")
            if r["summary"]:
                lines.append("```diff")
                lines.append(r["summary"])
                lines.append("```")
                lines.append("")

    lines.extend(
        [
            "---",
            "",
            f"Run programmatic diffs via the hosted Apify Actor at [{APIFY_ACTOR_URL}]({APIFY_ACTOR_URL}), or request a private 20–100 competitor pricing & Terms-of-Service digest at [{PASTLIGHT_URL}]({PASTLIGHT_URL}).",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="update_index.py")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--output", default="LIVE-PRICING-INDEX.md")
    parser.add_argument("--timeout", type=float, default=20.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    try:
        snapshots = fetch_snapshots(args.endpoint, args.timeout)
    except (urllib.error.URLError, TimeoutError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"error: failed to fetch radar snapshots: {exc}", file=sys.stderr)
        return 1

    rows = normalize_snapshots(snapshots)
    if not rows:
        print("error: radar endpoint returned zero vendor snapshots", file=sys.stderr)
        return 1

    rendered = render_live_index(rows, args.endpoint)
    output_path = pathlib.Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    previous = output_path.read_text(encoding="utf-8") if output_path.exists() else ""
    if rendered != previous:
        output_path.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"updated {output_path} ({len(rows)} vendors)")
    else:
        print(f"unchanged {output_path} ({len(rows)} vendors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
