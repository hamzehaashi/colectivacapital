# Maintenance and launch checklist

| Check | Owner / evidence |
|---|---|
| Keep inputs synthetic and scrub exports before sharing | Release owner |
| Confirm economics: which bills are retained, timing of replacement, and funding assumptions | ChiEAC reviewer / finance fellow |
| Amend sample hours and cost ranges only with permitted, de-identified input | ChiEAC |
| Request a native Spanish review of the interface and both guide/export languages | ChiEAC |
| Run two instructor usability sessions with aliases; never commit their raw data | ChiEAC |
| Run Python tests and spreadsheet recomputation | Release owner |
| Publish from the approved GitHub and Streamlit organization | ChiEAC / release owner |
| Test phone, public signed-out access, both languages, fresh input import, PDF/Excel/JSON | Release owner |
| Review demo and commit identifiers; tag v1.0 only after stakeholder acceptance | ChiEAC / release owner |

## Partner-branded instance
Copy the repository into a partner-approved private staging workspace. The theme is in .streamlit/config.toml; replace logo, display name and benchmarks only with written brand approval. Set name and benchmark_en / benchmark_es in brand.json. Set logo to a local filename under app/ or leave it null (no third-party tracking image). Edit data/shared_scenario.csv for vetted local cost assumptions, retaining original seed data in a separate scenario file. Keep data assumptions separate from translation copy. Test both languages and verify the logo and local defaults in environment and exports. The original ChiEAC brand is not covered by the source-code license.

## Maintenance
Update requirements in a test branch. Run the suite and verify Excel recalc and PDF pagination in both examples. Reset Streamlit to the previous approved commit if anything regresses. See decisions.md for formula assumptions. Treat returned surveys or sensitive budgets as confidential, separate from this repository.
