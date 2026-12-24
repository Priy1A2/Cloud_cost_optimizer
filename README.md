# Cloud Cost Optimizer

A command-line tool that takes a plain-English project description and produces a cloud cost report with optimization recommendations. An LLM extracts the project profile, generates realistic mock billing data and suggests savings. Plain Python does all the arithmetic.

## How it works

```
project_description.txt
        |
        v   LLM
project_profile.json
        |
        v   LLM
mock_billing.json            (3 months, 15-18 records)
        |
        v   Python (totals, variance)  +  LLM (recommendations)
cost_optimization_report.json
        |
        v
CLI: view in terminal, export JSON / HTML
```

1. **Profile extraction.** The description is sent to an LLM, which returns the project name, monthly budget in INR, tech stack and non-functional requirements. No rules or regexes are involved.
2. **Billing generation.** From the profile, the LLM produces mock billing for the last three completed months. Every month covers compute, database, storage, networking and monitoring, and stays close to the budget.
3. **Analysis.** Python computes the total, per-service costs, budget variance and high-cost services for the latest month.
4. **Recommendations.** The LLM suggests 6 to 10 optimizations across AWS, Azure, GCP and open-source or free-tier options. Python then corrects the numbers (see Design decisions).

## Requirements

- Python 3.10 or newer
- An API key for an OpenAI-compatible chat endpoint (Hugging Face Inference or Groq are supported out of the box)

## Setup (Windows, PowerShell)

```powershell
git clone https://github.com/Priy1A2/Cloud_cost_optimizer.git
cd Cloud_cost_optimizer

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
```

Open `.env` and fill in the key for the provider you want to use.

### Configuration

| Variable | Purpose |
|---|---|
| `LLM_PROVIDER` | `huggingface` or `groq` |
| `HF_TOKEN`, `HF_MODEL`, `HF_API_URL` | Hugging Face settings |
| `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_API_URL` | Groq settings |
| `LLM_TIMEOUT` | Request timeout in seconds (default 90) |
| `LLM_MAX_TOKENS` | Maximum reply length (default 4096) |


### Choosing a provider

The default is the Hugging Face Inference API. Its router needs paid credits, and my free account returned HTTP 402, so I developed and tested against **Groq with `openai/gpt-oss-20b`**. Switch with one line in `.env`:

```
LLM_PROVIDER=groq
```

Model availability changes often. If you get a 404 `model_not_found`, pick a current chat model from your provider's model list and set it in `.env`. Any other OpenAI-compatible provider can be added as one entry in the `PROVIDERS` dictionary in `app/config.py`.

## Usage

```powershell
python cost_optimizer.py
```

```
=== AI Cloud Cost Optimizer ===
1. Enter a new project description
2. Run Complete Cost Analysis
3. View Recommendations
4. Export Report
5. Exit
```

| Option | What it does |
|---|---|
| 1 | Paste a description and type `END` on its own line. It is saved to `data/project_description.txt`, and the profile is written to `data/project_profile.json`. |
| 2 | Generates the billing and the report, then prints the totals. |
| 3 | Prints every recommendation with cost, savings, effort, risk, providers and steps. |
| 4 | Exports the report as JSON, HTML or both to `data/exports/`. |

### Example

Input:

```
Hi, I want to build a market analysis tool for e-commerce. The tool should track
the highest-selling products each month. For the front end, I am using React, for
the backend Node.js, and MongoDB for storing the data. I'll use Nginx as a proxy
server and AWS for hosting. My monthly budget is 3000.
END
```

Output of option 2:

```
Billing month : 2026-11
Total cost    : ₹3,059.85
Budget        : ₹3,000.00
Variance      : ₹+59.85 (OVER budget)
Recommendations: 7
```


One of the recommendations from option 3:

```
2. Migrate DocumentDB to self‑managed MongoDB on EC2 (open source)  [open_source]
   Service   : DocumentDB
   Cost      : ₹1,328.00 -> save up to ₹800.00
   Effort    : medium | Risk: medium
   Providers : AWS
```

Complete generated files are in [`samples/`](samples/):
`project_description.txt`, `project_profile.json`, `mock_billing.json`, `cost_optimization_report.json`.

## Project structure

```
cost_optimizer.py        entry point
app/
  cli.py                 menu loop and printing
  config.py              .env loading, provider settings, file paths
  llm_client.py          the only module that talks to the LLM
  prompts.py             all prompt templates
  schemas.py             JSON Schemas and business-rule validation
  profile_extractor.py   stage 1
  billing_generator.py   stage 2
  analyzer.py            cost maths, no LLM
  recommender.py         stage 3, merges LLM output with the analysis
  exporter.py            JSON and HTML export
  storage.py             reading and writing data files
  errors.py              custom exceptions
tests/                   pytest suite, LLM calls are mocked
samples/                 example input and output files
```

## Design decisions

**Python does the arithmetic, the LLM does the writing.** LLMs are unreliable at sums. Totals, variance and savings are calculated in `analyzer.py`. After the LLM returns recommendations, `recommender.py` overwrites each `current_cost` with the real figure and caps `potential_savings` at that cost.

**The report covers the latest month.** The billing spans three months, which gives a realistic time series and fits the 12 to 20 record requirement. `total_monthly_cost` is the latest month's total, and `analysis.billing_month` says which one. I chose this over an average because an average hides recent growth, and an optimizer should react to the current bill.

**Savings are capped per service.** Several recommendations can target the same service, such as right-sizing and reserved pricing for EC2. Adding them up would claim more savings than the service costs. The summary caps the combined savings of each service at that service's cost.

**Every LLM reply is validated.** See the next section.

## Validation and retry

LLM output is never trusted. `schemas.py` checks each reply in two layers:

1. **Shape**, using `jsonschema`: required fields, types, allowed values.
2. **Business rules**, in plain Python:
   - Billing has 12 to 20 records, exactly the expected months, all five categories in every month, and each month's total within 70 to 130% of the budget.
   - Recommendations number 6 to 10, include at least one `open_source` item, and cover AWS, Azure and GCP.

If a reply fails, `llm_client.py` retries once with a stricter prompt that includes the exact validation error, so the model knows what to fix. If it still fails, the user sees a one-line message naming the broken rule, not a stack trace. Replies wrapped in markdown fences or surrounded by extra text are handled before validation.

The profile has one extra rule: if the description has no budget, the tool asks for one immediately instead of retrying, since the model cannot invent it.

## Tests

```powershell
python -m pytest -q
python -m ruff check .
```

The tests cover the analyzer, JSON extraction, schema rules, provider settings and the profile extractor. The extractor tests replace the LLM with a mock, so they run offline and need no API key.

## Limitations

- The billing is synthetic and the savings figures are LLM estimates, not real pricing data.
- The billing has at most 6 records per month, so small components such as caches, queues and email services are left out of the analysis. Recommendations only cover services that appear in the billing.
- The model can still suggest options that don't fit the workload, such as a CDN for real-time video. The prompt discourages this, but recommendations should be reviewed by a person.
- Smaller models fail validation more often, usually on monthly totals. A larger model fixes most cases by changing `GROQ_MODEL` or `HF_MODEL`.
- Free-tier providers enforce rate limits. The app reports HTTP errors such as 402, 404 and 429 clearly but does not wait and retry automatically.
- The Hugging Face path is implemented but I could not test it end to end because of the credits issue above.
- Only the latest month is analyzed. There is no trend analysis across months yet.


## Tools used

- **Claude** for planning, architecture guidance and code review. I wrote the code, ran the tests, and debugged the provider issues myself.
- **pytest** for tests
- **Ruff** for linting and formatting

  
