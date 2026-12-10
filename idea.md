# Streamlit app: Mango RAG test-set auditor

## Purpose
A multi-page dashboard that works through Tasks 105.1 to 105.5 in order. Each page shows the numbers, a chart and a one-line takeaway, so the whole argument reads as: the 0.91 is inflated, here is why, and here is the fix.

## Tech and structure
- Python 3.10+, with `streamlit`, `pandas`, `numpy`, `plotly`, `scipy` and `scikit-learn`.
- Files: `app.py` (sidebar navigation, one function per page), `data.py` (the three given tables as dicts and dataframes) and `utils.py` (helpers).
- Helpers in `utils.py`:
  - `wilson_interval(p, n, conf)`
  - `allocate(total, shares)`, using largest-remainder rounding so the quotas sum exactly
  - `required_n(p, margin, conf)`
  - `chi_square_vs_expected(counts, shares)`
  - `overlap_metrics(question, chunk)`
- Layout is `wide`. Use `st.metric` cards, `st.dataframe`, Plotly charts, and `st.info`/`st.success`/`st.warning` for takeaways.
- Colours: green for good, amber/red for defects, blue for synthetic, grey for corpus, purple for real.
- Sidebar: a page radio and global settings (synthetic total 600, audit sample 120, test-set size 300, confidence level 95%).

## Page 1: Overview
- Three metric cards: synthetic recall@5 0.91, "good synthetic" 0.80, real 0.72, plus a fourth card showing the inflation gap (0.91 − 0.72 = 19 points).
- A short problem summary and a table listing the five tasks with their deliverables.
- Banner: "Do not release on the 0.91."

## Page 2: Quality audit (Task 105.1)
- Editable table (`st.data_editor`) of the five findings: 66, 22, 14, 9, 9. Validate that the counts sum to the sample size.
- Computed share column: 55.0%, 18.3%, 11.7%, 7.5%, 7.5%.
- Charts: a donut or horizontal bar with good in green and defects in amber/red, and a stacked bar of the 600 questions split into usable and unusable.
- Usable estimate: show the formula (66/120 × 600 = 330) and a Wilson confidence interval (about 277–383 at 95%).
- A table scaling each defect to 600: 110 leaky, 70 trivial, 45 unanswerable, 45 wrong answer.
- Takeaway: "About 45% of the synthetic set is unusable as generated."

## Page 3: Why the score is inflated (Task 105.2)
- **Waterfall chart:** 0.91 → −0.11 (removing leaky, trivial and bad questions) → 0.80 → −0.08 (real-user shift) → 0.72.
- **Error-bar chart:** recall with Wilson 95% intervals for n = 600, 66 and 40 (about ±2.3, ±9.6 and ±13.9 points). The real-question interval overlaps the clean-synthetic one, which shows the 0.80 vs 0.72 gap may be partly noise.
- **Leakage demo:** a small panel with 5 hard-coded sample chunks and a dropdown of preset questions (leaky, trivial, realistic grower phrasing in Marathi-English). Show word overlap, longest shared word run, and the TF-IDF rank of the gold chunk. Leaky questions rank first, and realistic ones may not.
- **Text panels:**
  - (a) How leakage and trivial questions inflate retrieval.
  - (b) Reasons for the remaining gap: topic mix, grower phrasing and Marathi, multi-step questions, questions written with the chunk in view, and a small real sample.

## Page 4: Coverage bias (Task 105.3)
- Table with corpus %, synthetic %, real % and difference (synthetic − real): hot-water −16, residue +13, packhouse +11, phytosanitary −16, general +8. Colour the cells and add an "under-represented/over-represented" flag.
- Charts: a grouped bar (corpus vs synthetic vs real per topic) and a diverging bar of the differences.
- Insight: synthetic shares sit within 3 points of corpus shares, while real shares differ by up to 16. Generation from chunks copies the corpus, not demand.
- Chi-square test of the 40 real questions (12, 10, 4, 10, 4) against the synthetic shares: χ² ≈ 24.2, df = 4, p < 0.001.
- Stratified plan: a slider for test-set size (default 300) that outputs 90, 75, 30, 75, 30. Show a bar chart, a warning if any topic gets fewer than 30, and a CSV download.
- Text: why hot-water and certificate questions are under-represented (short procedural sections produce fewer chunks, but growers ask about them most).

## Page 5: Generation pipeline (Task 105.4)
- The 7-stage flow drawn with `st.graphviz_chart`: quotas → seeds → generate → filter → review → freeze → refresh, with a loop back to stage 1.
- One expander per stage with the detail (as in the pipeline plan), including the generation prompt template in `st.code`.
- **Funnel simulator:** sliders for raw volume (default 750) and pass rates for the overlap filter, triviality check, answerability check and dedup (defaults 75%, 90%, 80%, 95%). Show a Plotly funnel and compute "raw questions needed for 300" = 300 / product of pass rates (about 585 at the defaults). Flag red if the final count is below the target.
- A sample table of about 8 illustrative questions with language, type, overlap score, answerable flag and decision with reason (label it "illustrative").

## Page 6: Release decision (Task 105.5)
- **Sample-size calculator:** inputs are expected recall (0.72), margin of error and confidence. Output is n = z²·p(1−p)/e², with a table (±10 → 78, ±7 → 158, ±5 → 310) and a curve of n against margin.
- **Per-topic floor:** the smallest real topic share is 10%, and 30 ÷ 0.10 = 300. Together with the ±5 result, this is the basis for recommending about 300 real questions, with a checkpoint at about 100.
- **Release-gate check:** inputs are target recall and current real recall with n. It shows the Wilson interval for 0.72 at n = 40 (about 0.56–0.84) and a status badge: "Hold release, evidence too weak". The rule is that the interval's lower bound must meet the target and every topic must stay above a floor.
- **Release note:** a prefilled `st.text_area` with the decision (real, stratified questions decide the release; synthetic is for development only), the sample-size reasoning and next steps, with a `st.download_button` to export it as `.md`.

## Acceptance checks
- The audit shares sum to 100% and the counts to 120.
- The usable estimate shows 330.
- The coverage differences are −16, +13, +11, −16, +8.
- The allocation at 300 is 90, 75, 30, 75, 30.
- The recommended real-set size is about 300.
