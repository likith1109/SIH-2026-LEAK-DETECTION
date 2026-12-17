# Third-party attribution and provenance

Source: https://github.com/mukund01001/Water-Management-System-IIITB
Pinned commit: `cbc4b650dd343a06b25460386be2633f65994720` (retrieved 12 November 2026).

Project maintained by GitHub user **mukund01001**; described by its author as a campus water-management internship at IIIT Bangalore, guided by Dr. Jyotsana Bapat, Dr. Sasirekha GVK and Dr. Vinod. This integration is separate student work; no IIITB partnership, endorsement or authorship is implied.

The upstream README claims MIT licensing and links a LICENSE file, but no LICENSE/COPYING file exists in the retrieved Git tree and no separate dataset licence was found. Preserve this notice and seek clarification from the owner before public redistribution. This local development copy does not assert a new licence for upstream files. The project's original authors retain their rights.

`SOURCE_MANIFEST.json` records hashes for the selected pristine upstream files. Data history CSVs, the meter mapping workbook, relevant ingestion/detection scripts and the smallest Streamlit dashboard are downloaded directly from the pinned publisher for local audit by `scripts/download_campus_data.py`; their contents are excluded from this Git repository. Personal certificates, office documents, machine configuration and credentials are not required or copied.

`offline_dashboard.py` is adapted from `dashboard/water_dashboard.py`: relative paths replace a Windows home directory; a notice distinguishes recorded data and inferred alerts; the mismatched spike-table schema is displayed without nonexistent columns; misleading simulated control buttons are omitted. Headings explicitly identify unvalidated aggregation, generated historical forecasts and inferred alerts. Original retained separately. No upstream preprocessing/forecasting or actuator code is run.

The history files are publisher-described recordings, not independently authenticated measurements. Supplied forecasts and anomaly/leak alert CSVs are generated outputs, not observed leak labels. Original history fields explicitly label litres; the integration derives interval volume/rate from cumulative totalizers and retains traceable source file/row references.
