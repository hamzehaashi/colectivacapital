# Verification record

## Review build v1.0.0-rc.2

- Reran the suite: 55 tests passed. All 3,884 spreadsheet formulas are unchanged from rc.1 and independently recalculated in LibreOffice within one cent.
- Checked both language views, the new optional-input sections, applying a split across pages, both samples, the risk and forecast screens, PDF/Excel/JSON downloads, JSON reload, and the 390 px home screen in Chromium.
- Confirmed the new walkthrough decodes as H.264/AAC. It uses a synthetic narrator, not Hamze's voice. App hosting, native Spanish review, instructor testing and sign-off remain pending.

## Original release checks

- Python/pytest: 55 tests passed, covering both original sample scenarios, penny allocation, break-even edge cases, fairness, capacity, reserve/waterfall, stress/exit, forecast, NPV/payback, file validation and export/reload.
- Independent formula check: regenerated both Excel files from the Python engine; reopened and recalculated XLSX files in LibreOffice Calc. Compared returned formula cells with the engine-seeded cells: 1,644 for sample 3 and 2,240 for sample 5; no formula errors and no numeric difference greater than or equal to one cent. The forecast, savings, sensitivities and allocations are included. Scenario and schedule snapshot sheets are intentionally not formula-driven.
- Driver edit: changed monthly rent to $3,000, years to 3, allocation to revenue, initial reserve to $750, retained admin to 40%, annual capital return to 12%, and patronage payout to 70%. Recalculated Excel and compared to a fresh Python-driven export of those inputs: 1,644 formula cells, no differences greater than or equal to a cent.
- Local Chromium: English and Spanish navigation, two scenario sizes, desktop exports of PDF/XLSX/JSON, import of the downloaded JSON, and a 390 px phone-size landing screenshot. Not a native phone or public-hosting test.
- Visually inspected the sample summary, quick guide, and handoff PDFs; checked MP4 H.264/AAC decode and audio levels. Demo uses synthetic narration, not Hamze’s voice.
- Not verified: external deployment, real instructor usability, native Spanish review, publication, advisor formal sign-off. Stretch items Shapley and Monte Carlo not implemented. These are not represented as passed.
