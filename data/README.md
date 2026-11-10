# Course-provided raw data — controlled local storage only

The user-provided `fin_pred_data.zip` has 100 stock CSVs, one global CSV and `data/info.json`; its stock series span 2020-01-02 to 2026-08-31. The official Phase 1 target has dates through 2026-09-30; later days are not fully present here.

Run experiments from the repo root with `--zip /path/to/fin_pred_data.zip` (or place a local copy at `./fin_pred_data.zip`, which is gitignored).

**Do not upload the dataset to locations accessible by non-enrolled people, or use it outside the course competition.** The SDAI teaching PDF states this explicitly. A private GitHub repo is not a zero-leak guarantee. Keep credentials out of Git.

For continuity in another chat: [data manifest and exact SHA-256](../docs/DATA_MANIFEST.md), [official course rules and source PDFs](../docs/COURSE_SOURCE_GUIDE.md), [research progress](../docs/PROJECT_CONTEXT.md).

The original PDF files and ZIP are not in GitHub. To inspect original plots or run the model, retrieve them from the original source or reattach in the new chat. GitHub contains text extracted from the original PDF files for searching only.
