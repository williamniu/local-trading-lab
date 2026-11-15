"""Card 47 S7: one JSON + one-page HTML per gated hypothesis card, and an independent recheck
that every reported number equals the ledger record it came from."""
import html
import json

from .store import ROOT, canonical, utc


def _folder(summary):
    return ROOT / "reports/research" / f"signal-lab-{summary['created_at'][:10].replace('-', '')}-{summary['card_id'][:8]}"


def _fmt(v, pct=False):
    if v is None:
        return "—"
    return f"{v * 100:+.2f}%" if pct else f"{v:+.4f}"


def _bars(rows, horizons):
    """Inline SVG: research signed mean IC per horizon for each parameter set (the IC decay)."""
    w, h, pad = 640, 180, 30
    vals = [r["signed_mean_ic"] for r in rows if r["signed_mean_ic"] is not None] or [0.0]
    top = max(0.02, max(abs(v) for v in vals))
    groups = sorted({canonical(r["params"]) for r in rows})
    slot = (w - 2 * pad) / max(1, len(horizons))
    bar = slot / (len(groups) + 1)
    mid = h / 2
    out = [f'<svg viewBox="0 0 {w} {h + 30}" width="100%" role="img" aria-label="IC decay">',
           f'<line x1="{pad}" y1="{mid}" x2="{w - pad}" y2="{mid}" stroke="currentColor" stroke-width="0.5"/>']
    shades = ["#1d9e75", "#378add", "#d85a30", "#7f77dd", "#ba7517", "#d4537e"]
    for i, hz in enumerate(horizons):
        x0 = pad + i * slot
        out.append(f'<text x="{x0 + slot / 2:.1f}" y="{h + 20}" font-size="12" text-anchor="middle" fill="currentColor">{hz}d</text>')
        for j, g in enumerate(groups):
            r = next((r for r in rows if canonical(r["params"]) == g and r["horizon"] == hz), None)
            if not r or r["signed_mean_ic"] is None:
                continue
            v = r["signed_mean_ic"]
            y = mid - (v / top) * (mid - 10)
            out.append(f'<rect x="{x0 + (j + 0.5) * bar:.1f}" y="{min(y, mid):.1f}" width="{bar * 0.9:.1f}" '
                       f'height="{abs(mid - y):.1f}" fill="{shades[j % len(shades)]}"><title>{html.escape(g)} h={hz}: {v:+.4f}</title></rect>')
    out.append("</svg>")
    legend = " · ".join(f'<span style="color:{shades[j % len(shades)]}">■</span> {html.escape(g)}' for j, g in enumerate(groups))
    return "".join(out) + f'<p class="mut">{legend} (scale ±{top:.3f})</p>'


def write(summary):
    folder = _folder(summary)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.json").write_text(canonical(summary))
    g = summary["gate"]
    v = summary.get("validation")
    horizons = sorted({r["horizon"] for r in summary["research"]})
    rows = "".join(
        f"<tr><td>{r['trial_id']}</td><td><code>{html.escape(canonical(r['params']))}</code></td><td>{r['horizon']}d</td>"
        f"<td>{r['valid_share']:.2f}</td><td>{_fmt(r['signed_mean_ic'])}</td><td>{_fmt(r['signed_nw_t'])}</td>"
        f"<td>{_fmt(r['excess_net'], True)}</td></tr>" for r in summary["research"])
    folds = ""
    if v:
        for i, f in enumerate(v["result"]["folds"], 1):
            p = f["portfolio"]
            folds += (f"<tr><td>Fold {i} {utc(f['window'][0])[:10]} → {utc(f['window'][1])[:10]}</td><td>{f['valid_share']:.2f}</td>"
                      f"<td>{_fmt(f['signed_mean_ic'])}</td><td>{_fmt(f['signed_nw_t'])}</td><td>{_fmt(p['top_net'], True)}</td>"
                      f"<td>{_fmt(p['pool_net'], True)}</td><td>{_fmt(p['excess_net'], True)}</td><td>{p['top_max_drawdown'] * 100:.1f}%</td></tr>")
        pooled = v["result"]["pooled"]
        folds += (f"<tr><td><b>Pooled validation</b></td><td></td><td>{_fmt(pooled['signed_mean_ic'])}</td>"
                  f"<td>{_fmt(pooled['signed_nw_t'])}</td><td></td><td></td><td>{_fmt(v['result']['net_excess_overall'], True)}</td><td></td></tr>")
    checks = "".join(f"<li>{html.escape(k)}: {'pass' if ok else 'fail'}</li>" for k, ok in (g.get("checks") or {}).items())
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Signal Lab Gate</title><style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#e2dfd8}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#161615;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f}}}}
:root[data-theme="dark"]{{--bg:#161615;--fg:#ecebe7;--mut:#a3a19b;--line:#33322f}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;padding:24px 16px;max-width:980px;margin:auto}}
table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left}}
.mut{{color:var(--mut)}}.wrap{{overflow-x:auto}}code{{font-size:12px}}</style></head><body>
<h1>{html.escape(summary['name'])}: {html.escape(g['verdict'])}</h1>
<p class="mut">{html.escape(summary['data_kind'])}. Card <code>{summary['card_id'][:16]}…</code> · protocol <code>{summary['protocol_id'][:16]}…</code> ·
code <code>{summary['code_hash'][:16]}…</code> · global trials N = {summary['n_trials_global']} · {summary['created_at']}</p>
<p>Gate: <b>{html.escape(g['verdict'])}</b>. Failed checks: {html.escape(', '.join(g.get('failed') or []) or 'none')}.
t required: {g.get('t_required') if g.get('t_required') is not None else '—'}. A PASS only allows card 48 candidacy; it is not approval.</p>
<ul>{checks}</ul>
<h2>Research window: IC decay (signed mean rank IC by holding days)</h2>{_bars(summary['research'], horizons)}
<div class="wrap"><table><tr><th>Trial</th><th>Params</th><th>Hold</th><th>Valid share</th><th>Signed IC</th><th>Signed NW t</th><th>Net excess</th></tr>{rows}</table></div>
<h2>Validation (selected: <code>{html.escape(canonical(summary['selected']['params'])) if summary.get('selected') else '—'}</code>,
{summary['selected']['horizon'] if summary.get('selected') else '—'}d)</h2>
<div class="wrap"><table><tr><th>Window</th><th>Valid share</th><th>Signed IC</th><th>Signed NW t</th><th>Top third net</th><th>Pool net</th><th>Net excess</th><th>Max DD</th></tr>{folds or '<tr><td colspan="8">Not run</td></tr>'}</table></div>
<p class="mut">Net = after 0.17% per side (0.02% fee + 0.15% stress) on turnover. Long only. The sealed window (from 2025-11-01) was not read.</p>
</body></html>"""
    (folder / "index.html").write_text(page)
    return str(folder.relative_to(ROOT))


def recheck(path, ledger):
    """Compare every trial number in a report.json with the ledger row it cites. Returns mismatches."""
    summary = json.loads((ROOT / path / "report.json").read_text())
    rows = {r["id"]: r for r in ledger.rows()}
    bad = []
    for r in summary["research"]:
        stored = json.loads(rows[r["trial_id"]]["result"])["result"]
        for k in ("valid_share", "signed_mean_ic", "signed_nw_t"):
            if stored[k] != r[k]:
                bad.append((r["trial_id"], k))
        if stored["portfolio"]["excess_net"] != r["excess_net"]:
            bad.append((r["trial_id"], "excess_net"))
        if rows[r["trial_id"]]["status"] != "DONE" or rows[r["trial_id"]]["card_id"] != summary["card_id"]:
            bad.append((r["trial_id"], "status/card"))
    v = summary.get("validation")
    if v:
        stored = json.loads(rows[v["trial_id"]]["result"])
        if canonical(stored) != canonical(v):
            bad.append((v["trial_id"], "validation"))
    return bad
