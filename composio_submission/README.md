# Composio app research submission

Open **results/index.html** directly in a browser. The report and downloadable datasets are bundled. The report works offline, including search, filters, source excerpts and accuracy checks. Opening a publisher's source link needs internet access.

## Run the research agent

Use Python 3.11 or newer. The standard run has zero Python package dependencies and needs public internet access. In a terminal inside this folder run:

```sh
python -m agent run --app Notion
python -m agent run --all
python -m agent verify
python -m unittest discover -s tests
```

A one-app run writes to `single_run/` and preserves the full report. `--app` accepts a roster name or ID. `run --all` regenerates `results/`. Use `--out another_folder` to keep a separate snapshot. Use `--refresh` to retry blocked pages and update cached sources. `--workers 4` limits concurrent apps. On Windows, `py -3` can replace `python`. No account creation, toolkit execution, or publishing is part of the default run.

The supplied assignment is [Composio's Product Ops take-home](https://composio.notion.site/AI-Product-Ops-Intern-The-take-home-assignment-391f261a6dfe80e9946bee899d3a3762). All 100 IDs, categories, names and domain hints were transcribed from the roster provided in chat. The Paygent Connect hint does not identify an unambiguous documentation URL. Editorial overviews identify the products for navigation. Source-derived descriptions are separate.

## How it works

1. **Discover and collect.** `apps.csv` contains curated seed URLs. The collector fetches them and follows up to two relevant same-host documentation links. It normalizes text, records the final URL, retrieval time and text digest, caches successful responses, and records retrieval errors. Empty and login-only documents might yield no usable facts.
2. **Extract.** The keyless baseline searches the first retrieved page. The grounded pass searches all retrieved pages for rule-based candidates. Both are extraction passes over documentation. A set of observed methods can be incomplete. In particular, API keys, bearer headers and OAuth protocols describe different aspects of authentication and can coexist.
3. **Verify.** The automated verifier checks literal quotations against retrieved text. Structured OpenAPI counts come from explicitly mapped versions in the APIs.guru catalog. Count each HTTP method/path operation, then classify under 20 as narrow, 20–99 as medium, and 100+ as broad. Multi-product APIs may have other specifications. A quote match establishes provenance; product scope and entitlement still require interpretation.
4. **Decide.** Keep sandbox, credential creation, and production access separate. Free credentials can have usage charges. Only derive a ready verdict where the pipeline has access, auth and surface evidence. Admin gates and paid plans are recorded as buildable with effort. Vendor approval triggers outreach. CLI interfaces get a distinct skill/CLI verdict. Unknown is an acceptable result. The final dataset records per-field status, scope, evidence and overrides.
5. **Report.** The static page computes headline counts from the final records. JSON/CSV, category patterns, review queue, three earlier passes and an accuracy report sit beside it. The manifest checks file integrity relative to the bundled manifest. It is unsigned.

## Verification and human work

The committed 30-ID sample uses seed 4182 and three apps per category. Ten are assigned to tuning and twenty to held-out review. `eval/checks.csv` contains a smaller AI-reviewed set of individual positive assertions for which a source quotation was available. The report scores membership for list-valued assertions. These checks are incomplete and favor accessible documents. A supplied source annotation can overlap a check, so movement in the final column includes that editorial work. Automated and annotated outcomes are shown separately. Source annotations were authored by an AI and are recorded in `source_notes.csv`. No human accuracy claim is included in this snapshot.

To evaluate independently, research the IDs in `eval/sample.json` before consulting the output. Copy `eval/gold.example.csv` to `eval/gold.csv`, and enter one row per held-out app and field with the independently determined value, URL and quote. Use enum names in `agent/research.py` and join multi-value answers with `|`. The scorer compares the complete set for human gold labels. A missing result counts as a miss against a known truth. Rerun the agent to publish the scores. Preserve the pre-correction evaluation.

For corrections, copy `eval/human.example.csv` to `eval/human.csv`. Supply a field, allowed value, official source URL, an exact quote and a scope note. Use a URL that the collector retrieves for that app. Each accepted correction is logged in the app record. Rerun with an alternate output folder. Keep review labels separate from corrections.

## Optional model and browser checks

With an OpenAI API key available as an environment variable named `OPENAI_API_KEY`, pass `--model` to enable a tool-free extraction call and a separate verification prompt. Set `RESEARCH_MODEL` to select a JSON-capable model. This sends bounded excerpts of public documentation to the provider and may incur charges. Model token usage is recorded per app. No keys or model outputs from a paid run are included. The default pipeline uses curated discovery and standard HTTPS; it does not require a Composio connection.

For targeted browser cross-checks on a machine that supports Chromium's sandbox, install the optional Playwright package and Chromium (`python -m pip install playwright`, then `python -m playwright install chromium`). Run:

```sh
python -m agent.browser_review 27 https://core.telegram.org/bots/api --quote "The Bot API is an HTTP-based interface"
```

The checker uses a fresh browser context, limits page requests to the seed hostname, and saves a timestamped receipt under `eval/browser/`. Inspect the result before entering a correction. Browser checks do not automatically overwrite records.

## Limits and operations

- Coverage depends on seed quality, document availability, JS rendering, and the precision of extraction rules. A successful HTTP request alone is insufficient. Failed fetch attempts and unresolved fields are available for follow-up.
- Product hints and seeded document selection are human-operable inputs. To research a new app, add a unique ID, category, name, overview and pipe-separated official HTTPS source URLs to `apps.csv`. The 100-app roster test checks the assignment snapshot.
- The cached text is local scratch data and is omitted from the distributed ZIP. Retrieval timestamps and evidence travel with the results. Fresh runs may change as publishers update pages. Per-app elapsed times include cache use when applicable. The bundled run used zero paid model calls.
- The batch fetcher is for a trusted local roster. It rejects private addresses and rechecks redirects. DNS and proxy behavior depend on the environment. No public request endpoint is exposed.
- The package is prepared for local review. Publishing the results directory and source repository is a separate step.

An optional container recipe is included. Build with `docker build -t composio-research .` and run `docker run --rm composio-research verify` to verify the bundled results. The image uses a non-root account. The default Python CLI was tested directly; this Docker recipe has not been built in the supplied environment.
