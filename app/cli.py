from . import config
from .billing_generator import generate_billing
from .errors import InputError, OptimizerError
from .exporter import export_html, export_json
from .profile_extractor import extract_profile
from .recommender import generate_report
from .storage import read_json, write_json, write_text

MENU = """
=== AI Cloud Cost Optimizer ===
1. Enter a new project description
2. Run Complete Cost Analysis
3. View Recommendations
4. Export Report
5. Exit
"""


def read_multiline(prompt: str) -> str:
    """User types text, then 'END' on its own line (pasting multi-line text works)."""
    print(prompt + " (type END on a new line to finish)")
    lines = []
    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _print_totals(analysis: dict) -> None:
    total = float(analysis["total_monthly_cost"])
    budget = float(analysis["budget"])
    variance = float(analysis["budget_variance"])
    status = "OVER budget" if analysis["is_over_budget"] else "within budget"
    print(f"Billing month : {analysis.get('billing_month', '-')}")
    print(f"Total cost    : ₹{total:,.2f}")
    print(f"Budget        : ₹{budget:,.2f}")
    print(f"Variance      : ₹{variance:+,.2f} ({status})")


def option_new_description() -> None:
    text = read_multiline("Enter the project description:")
    if not text:
        raise InputError("Project description cannot be empty.")
    print("Extracting profile...")
    profile = extract_profile(
        text
    )  # extract first, so a failure doesn't leave half-state
    write_text(config.DESCRIPTION_FILE, text)
    write_json(config.PROFILE_FILE, profile)
    # Old billing/report belong to the previous project, so remove them
    config.BILLING_FILE.unlink(missing_ok=True)
    config.REPORT_FILE.unlink(missing_ok=True)
    print(
        f"Profile saved for '{profile['name']}' "
        f"(budget ₹{profile['budget_inr_per_month']:,.0f}/month)."
    )


def option_run_analysis() -> None:
    profile = read_json(config.PROFILE_FILE)  # MissingFileError -> friendly message
    print("Generating billing...")
    billing = generate_billing(profile)
    write_json(config.BILLING_FILE, billing)
    print(f"Saved {len(billing)} billing records.")
    print("Analyzing and generating recommendations...")
    report = generate_report(profile, billing)
    write_json(config.REPORT_FILE, report)
    print()
    _print_totals(report["analysis"])
    print(
        f"Recommendations: {report['summary']['recommendations_count']} "
        "(choose option 3 to view)"
    )


def option_view_recommendations() -> None:
    report = read_json(config.REPORT_FILE)
    print(f"\n=== {report.get('project_name', 'Project')} ===")
    _print_totals(report["analysis"])

    for i, r in enumerate(report.get("recommendations", []), 1):
        print(f"\n{i}. {r['title']}  [{r['recommendation_type']}]")
        print(f"   Service   : {r['service']}")
        print(
            f"   Cost      : ₹{r['current_cost']:,.2f} -> save up to ₹{r['potential_savings']:,.2f}"
        )
        print(f"   Effort    : {r['implementation_effort']} | Risk: {r['risk_level']}")
        print(f"   Providers : {', '.join(r['cloud_providers'])}")
        print(f"   About     : {r['description']}")
        print("   Steps:")
        for n, step in enumerate(r["steps"], 1):
            print(f"     {n}. {step}")

    s = report["summary"]
    print("\n--- Summary ---")
    print(
        f"Total potential savings : ₹{s['total_potential_savings']:,.2f} ({s['savings_percentage']}%)"
    )
    print(f"High-impact recommendations: {s['high_impact_recommendations']}")


def option_export() -> None:
    report = read_json(config.REPORT_FILE)
    print("Export format: 1) JSON  2) HTML  3) Both")
    choice = input("Choose [3]: ").strip() or "3"
    if choice not in {"1", "2", "3"}:
        raise InputError("Invalid export choice. Enter 1, 2 or 3.")
    saved = []
    if choice in {"1", "3"}:
        saved.append(
            export_json(
                config.REPORT_FILE, config.EXPORT_DIR / "cost_optimization_report.json"
            )
        )
    if choice in {"2", "3"}:
        saved.append(
            export_html(report, config.EXPORT_DIR / "cost_optimization_report.html")
        )
    for path in saved:
        print(f"Saved: {path}")


def main() -> None:
    actions = {
        "1": option_new_description,
        "2": option_run_analysis,
        "3": option_view_recommendations,
        "4": option_export,
    }
    while True:
        print(MENU)
        try:
            choice = input("Choose an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if choice == "5":
            print("Goodbye!")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice. Enter 1-5.")
            continue
        try:
            action()
        except OptimizerError as e:
            print(f"\nError: {e}")
        except KeyboardInterrupt:
            print("\nCancelled.")
