# MedTech by the Numbers

Code and data behind **[MedTech by the Numbers](https://medtechbynumbers.substack.com)**, a weekly look at the global medical device market built on public data — with a U.S./global vs. Korea angle.

Each report answers one question with 1–3 charts and three takeaways. Everything here can be re-run from public sources.

## Reports

| Date | Report | Data |
|---|---|---|
| 2026-11-17 | [FDA's AI Device Boom, in Three Charts](reports/2026-10-14_fda-ai-devices/draft.md) | U.S. FDA AI-Enabled Medical Devices List (as of 2026-10-14) |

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
src/          shared code: data fetchers (fetch_*.py), chart style, config
templates/    starting files for a new report
reports/      one folder per report: analysis.py, charts/, output/, draft.md, sources.md
data/tableau/ cleaned CSV outputs (long format, UTF-8)
```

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
