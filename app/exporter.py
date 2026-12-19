import html
import shutil
from pathlib import Path


def export_json(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def export_html(report: dict, dest: Path) -> Path:
    esc = lambda value: html.escape(str(value))

    project_name = esc(report.get("project_name", "Cloud Cost Report"))
    analysis = report.get("analysis", {})
    total_cost = float(analysis.get("total_monthly_cost", 0.0))
    budget = float(analysis.get("budget", 0.0))
    variance = float(analysis.get("budget_variance", total_cost - budget))
    is_over_budget = variance > 0
    variance_class = "over-budget" if is_over_budget else "under-budget"
    variance_label = "Over budget" if is_over_budget else "Under budget"

    # Build service_costs table rows (handles dict or list formats)
    service_costs = analysis.get("service_costs", {})
    if isinstance(service_costs, dict):
        service_rows = "".join(
            f"<tr><td>{esc(service)}</td><td>₹{float(cost):,.2f}</td></tr>"
            for service, cost in service_costs.items()
        )
    else:
        service_rows = "".join(
            f"<tr><td>{esc(item.get('service', ''))}</td><td>₹{float(item.get('cost_inr', item.get('cost', 0))):,.2f}</td></tr>"
            for item in service_costs
        )

    # Build recommendations table rows
    rec_rows = "".join(
        f"<tr>"
        f"<td>{esc(r.get('title', ''))}</td>"
        f"<td>{esc(r.get('service', ''))}</td>"
        f"<td>₹{float(r.get('potential_savings', 0)):,.2f}</td>"
        f"<td>{esc(r.get('implementation_effort', ''))}</td>"
        f"<td>{esc(r.get('risk_level', ''))}</td>"
        f"<td>{esc(', '.join(r.get('cloud_providers', [])))}</td>"
        f"</tr>"
        for r in report.get("recommendations", [])
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{project_name} - Cost Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #222; }}
    h1, h2 {{ margin-bottom: 8px; }}
    .summary {{ margin-bottom: 20px; padding: 12px; background: #f6f8fa; border: 1px solid #ddd; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; }}
    th, td {{ border: 1px solid #ccc; padding: 8px 10px; text-align: left; }}
    th {{ background: #f0f0f0; }}
    .over-budget {{ color: #c62828; font-weight: bold; }}
    .under-budget {{ color: #2e7d32; font-weight: bold; }}
  </style>
</head>
<body>
  <h1>{project_name}</h1>
  <div class="summary">
    <p><strong>Total Cost:</strong> ₹{total_cost:,.2f}</p>
    <p><strong>Monthly Budget:</strong> ₹{budget:,.2f}</p>
    <p><strong>Variance:</strong> <span class="{variance_class}">₹{variance:+,.2f} ({variance_label})</span></p>
    <p><strong>Potential Savings:</strong> ₹{float(report.get("summary", {}).get("total_potential_savings", 0)):,.2f}</p>
  </div>

  <h2>Service Costs</h2>
  <table>
    <thead>
      <tr>
        <th>Service</th>
        <th>Cost (INR)</th>
      </tr>
    </thead>
    <tbody>
      {service_rows}
    </tbody>
  </table>

  <h2>Recommendations</h2>
  <table>
    <thead>
      <tr>
        <th>Title</th>
        <th>Service</th>
        <th>Potential Savings (INR)</th>
        <th>Effort</th>
        <th>Risk</th>
        <th>Cloud Providers</th>
      </tr>
    </thead>
    <tbody>
      {rec_rows}
    </tbody>
  </table>
</body>
</html>
"""

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html_content, encoding="utf-8")
    return dest
