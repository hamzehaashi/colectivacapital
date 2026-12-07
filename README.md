# ColectivaCapital
**Shared Wellness Business and Cooperative Finance Planner**  
ChiEAC Finance Fellow project • Project lead: Hamze Haashi • v1.0.0-rc.2

ColectivaCapital helps independent instructors answer three practical questions: Would sharing a studio save us money? What is a fair way to split the bill? Could we keep operating if a member leaves or demand falls?

## Run it locally
Python 3.11 or 3.12 is recommended. On a Mac, open Terminal, type `cd ` (with a space), then drag this folder into Terminal and press Return. From the project directory:

    python3.12 -m venv .venv
    source .venv/bin/activate       # Windows PowerShell: .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m streamlit run app/streamlit_app.py --server.address localhost

Open the local URL Streamlit prints. On the first screen choose the three- or five-instructor sample, then open **Compare costs**. Use **Split the bill** to compare all five rules, **Contributions and risks** to inspect reserves and exits, and **Download files** for the PDF, formula workbook and reloadable JSON. See the bilingual quick guide in the handoff package.

## Data and privacy
Both sample datasets are illustrative and retain the starter aliases and assumptions. Input files use the brief's headers; Excel imports accept this project's template or a model export. CSV replaces instructor rows and keeps the active shared settings. JSON restores both parts. The app has no database or accounts; uploads are handled in session memory. Do not enter names, actual payment credentials, addresses, or restricted business information. Public hosting is not required to inspect this release.

## Run tests
    python -m pip install -r requirements-dev.txt
    python -m pytest -q

- engine/model.py: Pydantic inputs and calculations
- engine/loaders.py: CSV/XLSX/JSON input and file validation
- app/streamlit_app.py: Streamlit entry point
- i18n/translations.json: English/Spanish interface copy
- exports/: bilingual PDF and live workbook builders
- data/: original illustrative starter samples and templates
- docs/: maintenance, calculation decisions and workshop materials

## Hosting and release
This repository is a private review copy. Keep any deployed app private until ChiEAC approves wider sharing. Use illustrative data only.

1. Go to [Streamlit Community Cloud](https://share.streamlit.io/) and connect the GitHub account with access to this repository.
2. Choose **Create app**. Select this repository, branch `main`, and entry point `app/streamlit_app.py`.
3. In **Advanced settings**, select Python **3.12**. No secrets, paid API or database are required.
4. After launch, confirm app visibility before sharing. Switch languages, load the sample JSON, and generate the PDF and Excel exports.

[Official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). Public release and ChiEAC sign-off are separate from private review.

## Credit and use
Prepared for Chicago Education Advocacy Cooperative (ChiEAC), based on Dr. Benjamin M. Drury's October 22, 2026 brief and Hamze Haashi's starter work. Implementation, testing and draft documentation were prepared with AI assistance. Native-speaker Spanish review, participant testing, public release, published posts and formal handoff sign-off are not represented as complete. ChiEAC owns the project name and brand under the brief. The MIT notice is for source code only, not project branding or third-party assets. Educational planning, not legal, tax, lending or accounting advice.
