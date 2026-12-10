#!/usr/bin/env python3
"""Generate docs/index.html from ALERTS.md for GitHub Pages."""
import datetime as dt
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ALERTS = os.path.join(HERE, "ALERTS.md")
DOCS_DIR = os.path.join(HERE, "docs")
OUT = os.path.join(DOCS_DIR, "index.html")


def parse_alerts():
    if not os.path.exists(ALERTS):
        return []
    jobs = []
    cur_date = ""
    # Matches lines like: - **Company** — [Title](url) (Location, pay) or similar markdown bullets
    link_re = re.compile(r"\[([^\]]+)\]\((https?://[^\)]+)\)")
    bold_re = re.compile(r"\*\*([^*]+)\*\*")
    tier_re = re.compile(r"\bTier\s+([ABCU])\b|≥ ₹24L|₹18–24L|likely < ₹18L", re.I)

    with open(ALERTS, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("## "):
                cur_date = line[3:].strip()
                continue
            if not line.startswith("- "):
                continue
            lm = link_re.search(line)
            if not lm:
                continue
            title, url = lm.group(1), lm.group(2)
            bm = bold_re.search(line)
            company = bm.group(1) if bm else "Company"
            rest = line[lm.end():].strip(" —-()")
            tier = "U"
            tm = tier_re.search(line)
            if tm:
                if tm.group(1):
                    tier = tm.group(1).upper()
                elif "24" in tm.group(0):
                    tier = "A"
                elif "18–24" in tm.group(0):
                    tier = "B"
                elif "<" in tm.group(0):
                    tier = "C"
            jobs.append({
                "date": cur_date,
                "company": company,
                "title": title,
                "url": url,
                "meta": rest,
                "tier": tier,
            })
    jobs.reverse()  # newest first
    return jobs


def main():
    os.makedirs(DOCS_DIR, exist_ok=True)
    jobs = parse_alerts()
    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    jobs_json = json.dumps(jobs, ensure_ascii=False)

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>India Entry-Level SDE Job Alerts</title>
  <style>
    :root {{ color-scheme: dark light; --bg: #0b0f17; --card: #121826; --text: #e5e7eb; --muted: #9ca3af; --border: #243044; --accent: #3b82f6; }}
    @media (prefers-color-scheme: light) {{ :root {{ --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #64748b; --border: #e2e8f0; --accent: #2563eb; }} }}
    body {{ font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 24px; line-height: 1.5; }}
    .wrap {{ max-width: 1000px; margin: 0 auto; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 20px; }}
    h1 {{ font-size: 1.5rem; margin: 0; }}
    .muted {{ color: var(--muted); font-size: 0.9rem; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; }}
    input, select {{ background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; font-size: 0.95rem; }}
    input {{ flex: 1; min-width: 220px; }}
    .list {{ display: grid; gap: 10px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; display: flex; justify-content: space-between; align-items: center; gap: 12px; }}
    .card a {{ color: var(--accent); text-decoration: none; font-weight: 600; }}
    .card a:hover {{ text-decoration: underline; }}
    .badge {{ font-size: 0.78rem; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--border); white-space: nowrap; }}
    .empty {{ text-align: center; padding: 40px; color: var(--muted); border: 1px dashed var(--border); border-radius: 10px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>India Entry-Level SDE Job Alerts</h1>
        <div class="muted">Updated: {html.escape(updated)} · <span id="count">0</span> roles</div>
      </div>
    </header>
    <div class="controls">
      <input id="q" type="search" placeholder="Search company, role, location..." />
      <select id="tier">
        <option value="">All pay tiers</option>
        <option value="A">Tier A (≥ ₹24L)</option>
        <option value="B">Tier B (₹18–24L)</option>
        <option value="C">Tier C (&lt; ₹18L)</option>
        <option value="U">Tier U (Unknown)</option>
      </select>
    </div>
    <div id="list" class="list"></div>
  </div>
  <script>
    const JOBS = {jobs_json};
    const q = document.getElementById('q');
    const tier = document.getElementById('tier');
    const list = document.getElementById('list');
    const count = document.getElementById('count');
    function render() {{
      const s = q.value.trim().toLowerCase();
      const t = tier.value;
      const filtered = JOBS.filter(j => (!t || j.tier === t) && (!s || (j.company + ' ' + j.title + ' ' + j.meta + ' ' + j.date).toLowerCase().includes(s)));
      count.textContent = filtered.length;
      if (!filtered.length) {{
        list.innerHTML = '<div class="empty">No postings recorded yet. Check back after the next scan!</div>';
        return;
      }}
      list.innerHTML = filtered.map(j => `
        <div class="card">
          <div>
            <div><strong>${{esc(j.company)}}</strong> · <a href="${{esc(j.url)}}" target="_blank" rel="noopener">${{esc(j.title)}}</a></div>
            <div class="muted">${{esc(j.date)}}${{j.meta ? ' · ' + esc(j.meta) : ''}}</div>
          </div>
          <span class="badge">Tier ${{esc(j.tier)}}</span>
        </div>
      `).join('');
    }}
    function esc(v) {{ return String(v).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
    q.addEventListener('input', render);
    tier.addEventListener('change', render);
    render();
  </script>
</body>
</html>
"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {OUT} ({len(jobs)} jobs)")


if __name__ == "__main__":
    main()
