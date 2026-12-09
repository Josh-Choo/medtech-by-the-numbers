# MedTech by the Numbers

Code and data behind **[MedTech by the Numbers](https://medtechbynumbers.substack.com)**, a weekly look at the global medical device market built on public data — with a U.S./global vs. Korea angle.

Each report answers one question with 1–3 charts and three takeaways. Everything here can be re-run from public sources.

## Reports

| # | Published | Report | Key finding | Data | Code |
|---|---|---|---|---|---|
| 1 | 2026-11-17 | [FDA's AI Device Boom, in Three Charts](https://medtechbynumbers.substack.com/p/fdas-ai-device-boom-in-three-charts) | Record 335 AI-enabled authorizations in 2025; three in four reviewed by radiology | FDA AI-Enabled Medical Devices List (as of 2026-10-14) | [folder](reports/2026-10-14_fda-ai-devices/) |
| 2 | 2026-11-24 | [Korea Is No. 2 in FDA 510(k)s. Here's What's Changing.](https://medtechbynumbers.substack.com/p/korea-is-no-2-in-fda-510ks-heres) | Korea has been No. 2 outside the U.S. for a decade; its 2023 peak and drop were mostly dental; Korean 510(k)s take about a month longer | openFDA 510(k) (as of 2026-11-20) | [folder](reports/2026-11-20_510k-by-country/) |
| 3 | 2026-12-01 | [Korea's Medical Device Licenses: A Decade in Three Charts](https://medtechbynumbers.substack.com/p/koreas-medical-device-licenses-a) | Korea licenses 7,000–8,000 devices a year; Korean-made devices caught up with imports; four in five high-risk (Class 3–4) licenses go to Korean-made devices | Korea MFDS device licenses via data.go.kr (as of 2026-11-25) | [folder](reports/2026-11-25_korea-mfds-approvals/) |
| 4 | 2026-12-08 | [Korea–U.S. Medtech Trade: Where Korea Runs a Surplus](https://medtechbynumbers.substack.com/p/koreaus-medtech-trade-where-korea) | Korea runs a USD 430M medtech deficit with the U.S., driven mostly by one catch-all import category; ultrasound is Korea's biggest surplus and its exports doubled in ten years | Korea Customs trade statistics via data.go.kr (as of 2026-11-28) | [folder](reports/2026-11-28_korea-us-trade/) |

New reports are added here after they are published.

## Data sources

| Source | Used for | Access |
|---|---|---|
| [U.S. FDA AI-Enabled Medical Devices List](https://www.fda.gov/medical-devices/artificial-intelligence-enabled-medical-devices/list-artificial-intelligence-enabled-medical-devices) | AI device authorizations | CSV download |
| [openFDA](https://open.fda.gov/apis/device/) | 510(k), PMA, recalls, device classification | Public API (CC0) |
| [Korea MFDS device approvals](https://www.data.go.kr/) | Korean device approvals | data.go.kr API (key required) |
| [Korea Customs item-by-country trade](https://www.data.go.kr/) | Korea–U.S. device trade | data.go.kr API (key required) |

Raw downloads are not stored in this repository; the scripts in `src/` fetch them again. Tidy, long-format outputs for Tableau are in `data/tableau/`.

## Structure

```
src/          shared code: data fetchers (fetch_*.py), chart style, Tableau export, config
templates/    starting files for a new report
reports/      one folder per report: analysis.py, charts/, output/, draft.md, sources.md
data/tableau/ cleaned CSV outputs, one per report, all in the same long format:
              topic | view | category | year | metric | value | unit | source | as_of
```

Every chart footer carries its source and data date; `save_chart` refuses to save a chart without them.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env    # add a data.go.kr key only if you need the Korean data
python reports/2026-10-14_fda-ai-devices/analysis.py
```

Note: fda.gov may block Python's HTTP client. On Windows, the FDA list is downloaded with `curl.exe`.

## Notes

- Public data only. Every chart shows its source and data date.
- Authorization counts do not measure market size, revenue or clinical adoption.
- This is not medical advice. Views are my own and do not represent my employer.
- Code is released under the [MIT License](LICENSE). Data remains subject to each source's terms of use.

Author: [Yeunwoong Choo](https://www.linkedin.com/in/yeunwoong-choo-9825b22b8/)
