# Implementation Plan: Mango RAG Test-Set Auditor

## Overview

This implementation plan breaks down the Mango RAG Test-Set Auditor into actionable coding tasks. The system is a multi-page Streamlit dashboard with statistical analysis, interactive visualizations, and export capabilities. The architecture follows a layered design: Dashboard → Data Manager → Statistics Engine → Visualization Engine → Export Manager.

The implementation progresses through seven phases: project setup, data layer, statistical utilities, page implementations, export functionality, testing, and deployment configuration.

## Tasks

- [x] 1. Project setup and development environment
  - Create project directory structure with pages/, tests/, assets/ folders
  - Create requirements.txt with dependencies: streamlit, pandas, numpy, plotly, scipy, scikit-learn, pydantic, weasyprint, pytest, pytest-cov
  - Create .streamlit/config.toml with layout="wide" and theme settings
  - Create README.md with installation instructions and usage guide
  - Create .gitignore for Python projects (venv/, __pycache__/, .pytest_cache/)
  - _Requirements: 13.1, 13.2, 13.3_

- [x] 2. Data models and validation layer
  - [x] 2.1 Create data.py with Pydantic models
    - Implement AuditFindings model with 5 integer fields (good_questions, lexical_leakage, trivial_questions, unanswerable_ambiguous, wrong_reference_answer) with field validators for non-negative values
    - Implement TopicDistribution model with topic_name (str) and three float fields (corpus_share, synthetic_share, real_share) constrained between 0 and 1
    - Implement RecallMetrics model with three float fields (all_synthetic, good_synthetic, real_questions) constrained between 0 and 1
    - Implement AuditData model aggregating findings, topics list, recall metrics, and config integers (synthetic_total=600, audit_sample_size=120, real_question_count=40)
    - _Requirements: 2.1_
  
  - [x] 2.2 Add hardcoded default data
    - Create DEFAULT_FINDINGS dict matching Table 105.1 (66, 22, 14, 9, 9)
    - Create DEFAULT_TOPICS list matching Table 105.2 with 5 topics and their corpus/synthetic/real shares
    - Create DEFAULT_RECALL dict matching Table 105.3 (0.91, 0.80, 0.72)
    - Implement load_default_data() function returning initialized AuditData instance
    - _Requirements: 2.1_
  
  - [x] 2.3 Implement CSV/JSON upload validation
    - Implement validate_csv_upload(file) function that parses CSV, validates schema, checks required columns, validates data types, returns (success, AuditData, error_message) tuple
    - Implement validate_json_upload(file) function with same validation logic for JSON format
    - Add validation for sum constraints: audit findings must sum to audit_sample_size, topic shares must sum to 1.0
    - Handle edge cases: empty files, malformed JSON, missing required fields, negative values
    - _Requirements: 2.2, 2.3, 2.4, 2.5_

- [x] 3. Statistical utilities foundation
  - [x] 3.1 Implement Wilson confidence interval
    - Write wilson_interval(p, n, confidence) function using Wilson score method
    - Formula: center = (p + z²/2n) / (1 + z²/n), margin = z × sqrt(p(1-p)/n + z²/4n²) / (1 + z²/n)
    - Use scipy.stats.norm.ppf for z-score calculation
    - Return (lower_bound, upper_bound, metadata) where metadata includes small_sample flag (n < 30), z_score, and method name
    - Handle edge cases: p=0, p=1, n=0, n=1, confidence outside valid range
    - _Requirements: 9.1, 9.2, 9.6_
  
  - [x] 3.2 Implement stratified allocation with largest-remainder rounding
    - Write allocate(total, shares) function that takes integer total and list of float shares
    - Calculate exact quotas: quota[i] = total × shares[i]
    - Assign floor(quota[i]) to each topic, calculate remainder
    - Sort topics by fractional part descending, distribute remainder items one by one
    - Validate output: sum of allocations equals total exactly, shares sum to 1.0 within tolerance
    - _Requirements: 9.5_
  
  - [x] 3.3 Implement sample size estimation
    - Write required_n(p, margin, confidence) function using formula n = z² × p(1-p) / e²
    - Return ceil of calculated sample size
    - Use same z-score calculation as Wilson interval
    - Validate inputs: p between 0 and 1, margin between 0.001 and 0.5, confidence between 0.80 and 0.999
    - _Requirements: 9.4_
  
  - [x] 3.4 Implement chi-square goodness-of-fit test
    - Write chi_square_vs_expected(observed_counts, expected_shares) function
    - Calculate expected counts: E[i] = sum(observed_counts) × expected_shares[i]
    - Compute chi-square statistic: χ² = Σ (O[i] - E[i])² / E[i]
    - Use scipy.stats.chi2 for p-value calculation
    - Return dict with chi_square, df, p_value, expected_counts
    - _Requirements: 9.3_
  
  - [x] 3.5 Implement overlap metrics for leakage detection
    - Write overlap_metrics(question, chunk) function
    - Tokenize and normalize text: lowercase, remove punctuation, split on whitespace
    - Calculate word_overlap_pct: 100 × (question words in chunk) / (total question words)
    - Find longest_run: longest consecutive sequence of question words appearing in chunk
    - Return dict with word_overlap_pct, longest_run, shared_words set, is_leaky flag (overlap > 70%)
    - _Requirements: 9.7_

- [x] 4. Checkpoint - Verify data and statistics layers
  - Ensure all tests pass for data models, validation, and statistical functions
  - Ask the user if questions arise

- [x] 5. Visualization engine and chart templates
  - [x] 5.1 Define color scheme constants
    - Create COLORS dict in utils.py with keys: good (green #10b981), defect_amber (#f59e0b), defect_red (#ef4444), synthetic (blue #3b82f6), corpus (grey #6b7280), real (purple #8b5cf6), neutral (#e5e7eb)
    - _Requirements: 10.4_
  
  - [x] 5.2 Implement chart creation functions
    - Write create_donut_chart(labels, values, colors, title) returning Plotly Figure with hole=0.4
    - Write create_waterfall_chart(stages, values, title) using Plotly Waterfall trace
    - Write create_error_bar_chart(categories, values, lower_bounds, upper_bounds, title) with Scatter trace and error_y
    - Write create_grouped_bar_chart(topics, corpus_shares, synthetic_shares, real_shares, title) with three Bar traces
    - Write create_diverging_bar_chart(topics, differences, title) using Bar trace with conditional coloring
    - Write create_funnel_chart(stages, counts, title) using Plotly Funnel trace
    - Write create_sample_size_curve(margins, sample_sizes, title) using Scatter trace with mode='lines+markers'
    - _Requirements: 10.5, 10.6, 10.7, 10.8, 10.9, 10.10_
  
  - [x] 5.3 Implement chart theming and configuration
    - Define DEFAULT_LAYOUT dict with height=400, margins, hovermode='closest', showlegend=True
    - Write apply_theme(fig) function that applies DEFAULT_LAYOUT to any Plotly figure
    - Enable hover tooltips and zoom/pan controls in layout
    - _Requirements: 10.1, 10.2, 10.3_

- [x] 6. Main application entry point
  - [x] 6.1 Create app.py with Streamlit configuration
    - Set page config: title="Mango RAG Test-Set Auditor", icon="🥭", layout="wide"
    - Initialize session_state.config with synthetic_total=600, audit_sample_size=120, test_set_size=300, confidence_level=0.95, real_question_count=40
    - Initialize session_state.data with load_default_data()
    - Initialize session_state.custom_data_loaded=False
    - _Requirements: 1.1, 1.2, 1.3, 1.4_
  
  - [x] 6.2 Implement sidebar navigation and global settings
    - Add sidebar title "🥭 Mango RAG Auditor"
    - Add number inputs for synthetic_total (100-10000, step 50), audit_sample_size (30-1000, step 10), test_set_size (50-1000, step 50)
    - Add slider for confidence_level (0.80-0.999, step 0.01)
    - Add radio navigation for 6 pages: Overview, Quality Audit, Inflation Analysis, Coverage Bias, Pipeline Design, Release Decision
    - Implement page routing using if/elif to import and call appropriate page render function
    - _Requirements: 1.1, 1.2, 1.6, 1.7_
  
  - [x] 6.3 Add data upload controls
    - Add file uploader for CSV/JSON in sidebar
    - On file upload, call validate_csv_upload or validate_json_upload based on extension
    - On success, update session_state.data and set custom_data_loaded=True, call st.rerun()
    - On failure, display error message in sidebar
    - Add "Reset to Default Data" button that restores load_default_data() and clears custom_data_loaded flag
    - Display status indicator showing whether custom or default data is active
    - _Requirements: 2.2, 2.6, 2.7_

- [x] 7. Page 1: Overview
  - [x] 7.1 Implement overview page rendering
    - Create pages/1_overview.py with render(data, config) function
    - Display warning banner using st.warning("⚠️ Do not release on the 0.91")
    - Create 4 columns with st.metric cards: Synthetic Recall@5 (data.recall.all_synthetic), Good Synthetic (data.recall.good_synthetic), Real Questions (data.recall.real_questions), Inflation Gap (all_synthetic - real_questions)
    - Display markdown section "## Problem Summary" with text explaining the Ratnagiri Mango Export Board RAG assistant context
    - _Requirements: 3.1, 3.2, 3.3_
  
  - [x] 7.2 Add tasks overview table and PDF export
    - Create tasks table with 5 rows showing Task 105.1-105.5 with deliverable descriptions
    - Display table using st.table or st.dataframe
    - Add PDF export button "📥 Download PDF Report" (placeholder implementation for now, full implementation in task 11.1)
    - _Requirements: 3.4_

- [x] 8. Page 2: Quality Audit
  - [x] 8.1 Implement editable findings table
    - Create pages/2_quality_audit.py with render(data, config) function
    - Convert AuditFindings to DataFrame with columns: Finding, Count
    - Display DataFrame using st.data_editor with key='findings_editor'
    - On edit, validate sum equals audit_sample_size, display error if mismatch
    - Calculate and display percentage shares: count / audit_sample_size × 100
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  
  - [x] 8.2 Create quality breakdown visualizations
    - Calculate good_pct = good_questions / audit_sample_size
    - Create donut chart with labels ["Good", "Leakage", "Trivial", "Unanswerable", "Wrong"] and counts, colors green for good and amber/red for defects
    - Create stacked bar chart showing usable_estimate vs (synthetic_total - usable_estimate) with colors
    - Display charts using st.plotly_chart with use_container_width=True
    - _Requirements: 4.7, 4.8_
  
  - [x] 8.3 Calculate and display usable estimate with confidence interval
    - Calculate usable_estimate = good_pct × synthetic_total
    - Call wilson_interval(good_pct, audit_sample_size, confidence_level) to get CI
    - Convert CI bounds to question counts by multiplying by synthetic_total
    - Display formula in st.latex or st.code: "Usable = (66/120) × 600 = 330"
    - Display estimate and CI in st.metric or st.info box
    - _Requirements: 4.5, 4.6_
  
  - [x] 8.4 Create scaled defects table and takeaway
    - For each defect category, calculate scaled_count = (count / audit_sample_size) × synthetic_total
    - Create DataFrame with columns: Defect Type, Scaled Count (rounded to integer)
    - Display table using st.dataframe
    - Calculate unusable_pct = (1 - good_pct) × 100
    - Display takeaway using st.info: f"About {unusable_pct:.0f}% of the synthetic set is unusable as generated."
    - _Requirements: 4.9, 4.10_

- [x] 9. Page 3: Inflation Analysis
  - [x] 9.1 Implement waterfall chart for recall progression
    - Create pages/3_inflation_analysis.py with render(data, config) function
    - Calculate defect_impact = data.recall.all_synthetic - data.recall.good_synthetic
    - Calculate real_shift = data.recall.good_synthetic - data.recall.real_questions
    - Create stages list: ["All Synthetic", "Remove Defects", "Good Synthetic", "Real User Shift", "Real Questions"]
    - Create values list: [0.91, -defect_impact, 0, -real_shift, 0] (cumulative waterfall)
    - Call create_waterfall_chart and display with st.plotly_chart
    - _Requirements: 5.1_
  
  - [x] 9.2 Create error bar chart with confidence intervals
    - Calculate Wilson CIs for three scenarios: (0.91, 600), (0.80, 66), (0.72, 40)
    - Create categories list: ["All Synthetic (n=600)", "Good Synthetic (n=66)", "Real (n=40)"]
    - Extract lower_bounds and upper_bounds from wilson_interval calls
    - Call create_error_bar_chart with values, bounds, and display
    - _Requirements: 5.2_
  
  - [x] 9.3 Build leakage demonstration panel
    - Create DEMO_CHUNKS list in assets/demo_chunks.json with 5-10 chunks covering 5 topics, each with id, topic, text fields
    - Create DEMO_QUESTIONS dict mapping chunk_id to list of question dicts with text, type (leaky/trivial/realistic), gold_rank fields
    - Add chunk selector dropdown using st.selectbox
    - Add question selector dropdown filtered by selected chunk
    - On selection, call overlap_metrics(question_text, chunk_text)
    - Display metrics: word_overlap_pct, longest_run, gold_rank in columns using st.metric
    - Highlight leaky questions (overlap > 70%) in red using st.error container
    - _Requirements: 5.3, 5.4, 5.5, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6, 16.7_
  
  - [x] 9.4 Add inflation explanation panels
    - Create st.expander for "How leakage and triviality inflate metrics" with detailed text explanation
    - Create st.expander for "Reasons for 0.80 to 0.72 gap" with bullet list covering topic mix, grower phrasing, Marathi language, multi-step questions, small sample size
    - _Requirements: 5.6, 5.7_

- [x] 10. Page 4: Coverage Bias
  - [x] 10.1 Create coverage comparison table
    - Create pages/4_coverage_bias.py with render(data, config) function
    - Build DataFrame with columns: Topic, Corpus %, Synthetic %, Real %, Difference
    - Calculate differences: synthetic_share - real_share for each topic
    - Apply color coding using st.dataframe with style.applymap: red for negative differences, amber for positive
    - Add flag column: "Under-represented" for differences < -0.05, "Over-represented" for > 0.05
    - _Requirements: 6.1, 6.2_
  
  - [x] 10.2 Implement grouped and diverging bar charts
    - Extract corpus_shares, synthetic_shares, real_shares from data.topics
    - Call create_grouped_bar_chart with topic names and three share lists
    - Call create_diverging_bar_chart with topic names and differences
    - Display both charts using st.plotly_chart
    - _Requirements: 6.3, 6.4_
  
  - [x] 10.3 Perform and display chi-square test
    - Calculate observed real question counts per topic from real_share × real_question_count
    - Extract expected_shares from data.topics (synthetic_share values)
    - Call chi_square_vs_expected(observed_counts, expected_shares)
    - Display results in st.info or st.metric: χ², df, p-value
    - Add interpretation text: "Synthetic and real distributions differ significantly (p < 0.001)"
    - _Requirements: 6.5, 6.6_
  
  - [x] 10.4 Build stratified allocation planner
    - Add slider for test_set_size (50-1000, default 300) using st.slider
    - Extract real_shares from data.topics
    - Call allocate(test_set_size, real_shares) to get question counts per topic
    - Create DataFrame with columns: Topic, Real Share, Allocation
    - Add warning column: "⚠️ Below 30" if allocation < 30, else "✓"
    - Display table using st.dataframe
    - Create bar chart showing allocations using Plotly Bar
    - Add CSV download button using st.download_button with DataFrame.to_csv()
    - _Requirements: 6.7, 6.8, 6.9, 6.10, 6.11_
  
  - [x] 10.5 Add coverage bias explanation
    - Add st.markdown section explaining why hot-water and certificate topics are under-represented
    - Text: "Short procedural sections produce fewer chunks, but growers ask about them most"
    - Explain that generation from chunks copies corpus distribution, not demand distribution
    - _Requirements: 6.12_

- [x] 11. Page 5: Pipeline Design
  - [x] 11.1 Create pipeline flowchart
    - Create pages/5_pipeline_design.py with render(data, config) function
    - Define PIPELINE_STAGES dict with 7 stages (quotas, seeds, generate, filter, review, freeze, refresh) and their titles, descriptions
    - Build Graphviz DOT string with 7 nodes and edges connecting them sequentially, plus edge from refresh back to quotas
    - Display using st.graphviz_chart
    - _Requirements: 7.1_
  
  - [x] 11.2 Implement stage expanders with generation prompt
    - For each stage in PIPELINE_STAGES, create st.expander with stage title
    - Display stage description in expander body
    - For 'generate' stage, display GENERATION_PROMPT_TEMPLATE in st.code block with language="text"
    - Template: "You are a mango grower from Ratnagiri asking questions about export rules. Topic: {topic}. Seed question: {seed}. Generate 5 realistic questions..."
    - _Requirements: 7.2, 7.3_
  
  - [x] 11.3 Build funnel simulator
    - Add sliders: raw_volume (100-2000, default 750), overlap_filter_pass (0.0-1.0, default 0.75), triviality_pass (0.0-1.0, default 0.90), answerability_pass (0.0-1.0, default 0.80), dedup_pass (0.0-1.0, default 0.95)
    - Calculate counts at each stage: start with raw_volume, multiply by each pass rate cumulatively
    - Create stages list: ["Raw", "Overlap Filter", "Triviality Check", "Answerability Check", "Deduplication", "Final"]
    - Calculate raw_needed = test_set_size / (product of all pass rates), round up
    - Call create_funnel_chart(stages, counts) and display
    - Display raw_needed in st.metric: "Raw Questions Needed for Target"
    - If final_count < test_set_size, display st.error with red flag "⚠️ Shortfall: {shortfall} questions"
    - _Requirements: 7.4, 7.5, 7.6, 7.7_
  
  - [x] 11.4 Create sample questions table
    - Define 8 illustrative questions as list of dicts with fields: language, type, overlap_score, answerable, decision, reason
    - Include mix of accepted and rejected questions
    - Convert to DataFrame and display using st.dataframe with column_config for formatting
    - Label table: "Illustrative Question Examples"
    - _Requirements: 7.8_

- [x] 12. Page 6: Release Decision
  - [x] 12.1 Implement sample size calculator
    - Create pages/6_release_decision.py with render(data, config) function
    - Add inputs: expected_recall (0.5-1.0, default 0.72), margin_of_error (0.01-0.20, default 0.05) using st.number_input or st.slider
    - Call required_n(expected_recall, margin, confidence_level) to calculate required sample size
    - Display result in st.metric: "Required Sample Size"
    - Create table for ±10%, ±7%, ±5% margins using DataFrame with columns: Margin, Required N
    - _Requirements: 8.1, 8.2, 8.3_
  
  - [x] 12.2 Generate sample size curve
    - Create margins list: np.linspace(0.03, 0.15, 25)
    - Calculate sample_sizes = [required_n(expected_recall, m, confidence_level) for m in margins]
    - Call create_sample_size_curve(margins, sample_sizes) and display
    - _Requirements: 8.4_
  
  - [x] 12.3 Calculate per-topic floor
    - Find min_real_share = min(topic.real_share for topic in data.topics)
    - Calculate min_per_topic = 30
    - Calculate floor_total = min_per_topic / min_real_share
    - Display calculation in st.info: "Smallest topic share is {min_real_share:.0%}, requiring {floor_total:.0f} questions for 30 per topic"
    - _Requirements: 8.5_
  
  - [x] 12.4 Implement release gate check
    - Add inputs: target_recall (0.5-1.0, default 0.75), current_recall (0.5-1.0, default 0.72), sample_size (10-500, default 40)
    - Call wilson_interval(current_recall, sample_size, confidence_level) to get CI
    - Determine status: "Release Approved" if ci_lower >= target_recall, else "Hold Release"
    - Display status in st.success (approved) or st.warning (hold) with colored badge
    - Display CI bounds and reason: f"CI lower bound ({ci_lower:.3f}) {'meets' if approved else 'below'} target ({target_recall:.3f})"
    - Display evidence strength: "strong" if sample_size >= 100 else "weak"
    - _Requirements: 8.6, 8.7, 8.8_
  
  - [x] 12.5 Generate release decision note
    - Create RELEASE_DECISION_TEMPLATE with sections: Summary, Sample Size Analysis, Next Steps
    - Prefill text area with template populated using current parameters
    - Use markdown format with YAML frontmatter including timestamp, confidence level
    - Add st.download_button to export as .md file: "📥 Download Release Decision"
    - _Requirements: 8.9, 8.10_

- [x] 13. Checkpoint - Verify all pages render correctly
  - Ensure all tests pass
  - Manually navigate through all 6 pages with default data
  - Verify charts display, interactions work, calculations are correct
  - Ask the user if questions arise

- [x] 14. Export functionality
  - [x] 14.1 Implement PDF report generation
    - Create exports.py with generate_pdf_report(audit_data, config, charts) function
    - Convert Plotly figures to PNG images using plotly.io.to_image(fig, format='png')
    - Build HTML document string using HTML_TEMPLATE with embedded chart images as base64
    - Convert HTML to PDF bytes using weasyprint.HTML(string=html).write_pdf()
    - Include timestamp, configuration values, all page content
    - Return PDF as bytes for download
    - _Requirements: 11.1, 11.2, 11.8_
  
  - [x] 14.2 Wire PDF export to Overview page
    - In pages/1_overview.py, add button click handler that calls generate_pdf_report
    - Collect current charts from all pages (may require caching or regeneration)
    - Use st.download_button with PDF bytes, filename="audit_report.pdf", mime="application/pdf"
    - Display success message on download trigger
    - _Requirements: 11.3_
  
  - [x] 14.3 Implement CSV exports
    - In pages/2_quality_audit.py, add CSV export for findings table: st.download_button with DataFrame.to_csv()
    - In pages/4_coverage_bias.py, CSV export already implemented in task 10.4
    - _Requirements: 11.4, 11.5_
  
  - [x] 14.4 Implement Markdown export
    - In pages/6_release_decision.py, Markdown export already implemented in task 12.5
    - Ensure YAML frontmatter includes generation timestamp
    - _Requirements: 11.6, 11.7, 11.8_

- [x] 15. Testing suite
  - [x] 15.1 Setup test infrastructure
    - Create tests/__init__.py empty file
    - Create tests/conftest.py with pytest fixtures: sample_audit_data(), sample_config()
    - Configure pytest in pytest.ini or pyproject.toml with test paths, coverage settings
    - _Requirements: 12.1_
  
  - [x] 15.2 Write unit tests for statistical functions
    - Create tests/test_utils.py
    - Test wilson_interval: known values (p=0.5, n=100 → check bounds), edge cases (p=0, p=1, n=1, n=0), small sample flag (n=25)
    - Test allocate: exact sum (allocate(100, [0.33, 0.33, 0.34]) → sum=100), largest remainder (allocate(10, [0.33, 0.33, 0.34]) → [3, 3, 4])
    - Test required_n: check formula (p=0.72, margin=0.05, confidence=0.95 → approximately 310)
    - Test chi_square_vs_expected: known distribution, verify χ² statistic and p-value range
    - Test overlap_metrics: known question/chunk pairs, verify overlap percentage, longest run, is_leaky flag
    - _Requirements: 12.2_
  
  - [x] 15.3 Write unit tests for data validation
    - Create tests/test_data.py
    - Test AuditFindings model: valid data accepts, negative values reject, pydantic validation
    - Test validate_csv_upload: valid CSV succeeds, missing columns fail, invalid data types fail, empty file fails
    - Test validate_json_upload: valid JSON succeeds, malformed JSON fails, schema violations fail
    - Test load_default_data: returns valid AuditData instance, shares sum to 1.0, counts sum to 120
    - _Requirements: 12.3, 12.6_
  
  - [x] 15.4 Write integration tests for page rendering
    - Create tests/test_pages.py
    - For each page module, test render function: mock Streamlit context, call render(sample_audit_data, sample_config), assert no exceptions
    - Test state updates: modify session_state values, verify calculations update correctly
    - Test data editor: simulate edit in findings table, verify sum validation triggers
    - _Requirements: 12.4, 12.5_
  
  - [x] 15.5 Write tests for export functionality
    - Create tests/test_exports.py
    - Test generate_pdf_report: verify PDF bytes returned, check length > 0, verify no exceptions
    - Test CSV export: verify valid CSV string format, check headers present
    - Test Markdown export: verify YAML frontmatter present, check markdown structure
    - _Requirements: 12.7_
  
  - [x] 15.6 Verify test coverage
    - Run pytest with coverage: pytest --cov=. --cov-report=term-missing --cov-report=html
    - Verify coverage >= 80% for core modules: data.py, utils.py, exports.py
    - Identify untested branches and add tests if necessary
    - _Requirements: 12.8_

- [x] 16. Deployment configuration
  - [x] 16.1 Create Dockerfile
    - Use Python 3.10 base image
    - Copy requirements.txt and run pip install
    - Copy application files
    - Expose port 8501
    - Set CMD to run streamlit: ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
    - _Requirements: 13.5_
  
  - [x] 16.2 Add Streamlit Cloud configuration
    - Create .streamlit/config.toml with theme settings, server settings
    - Verify requirements.txt includes all dependencies with appropriate versions
    - Test local deployment: streamlit run app.py and verify all pages load
    - _Requirements: 13.4, 13.6_
  
  - [x] 16.3 Update README with deployment instructions
    - Add sections: Local Installation, Running with Docker, Deploying to Streamlit Cloud
    - Include commands: pip install -r requirements.txt, streamlit run app.py, docker build, docker run
    - Add usage guide: navigating pages, uploading custom data, exporting reports
    - Add testing instructions: pytest command, coverage report
    - _Requirements: 13.3_

- [x] 17. Final checkpoint - End-to-end verification
  - Run full test suite: pytest --cov
  - Start application: streamlit run app.py
  - Navigate through all 6 pages with default data, verify all charts render
  - Test data upload: prepare sample CSV, upload, verify validation and calculations update
  - Test exports: download PDF report, CSV files, Markdown release decision, verify files are valid
  - Test configuration changes: adjust sliders/inputs, verify reactive updates across pages
  - Verify acceptance checks from requirements: audit shares sum to 100%, usable estimate is 330, coverage differences are correct, allocation at 300 is [90, 75, 30, 75, 30], recommended size is ~300
  - Ensure all tests pass, ask the user if questions arise

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP (none in this plan)
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at logical breakpoints
- Statistical functions are pure functions for testability
- Streamlit session state provides reactive updates across pages
- Charts use consistent Plotly configuration and color schemes
- Export functionality supports PDF, CSV, and Markdown formats
- Test suite achieves 80%+ coverage with unit and integration tests
- Deployment supports local, Docker, and Streamlit Cloud environments

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1"] },
    { "id": 2, "tasks": ["2.2", "2.3"] },
    { "id": 3, "tasks": ["3.1", "3.2", "3.3", "3.4", "3.5"] },
    { "id": 4, "tasks": ["4"] },
    { "id": 5, "tasks": ["5.1", "5.2", "5.3"] },
    { "id": 6, "tasks": ["6.1"] },
    { "id": 7, "tasks": ["6.2", "6.3"] },
    { "id": 8, "tasks": ["7.1"] },
    { "id": 9, "tasks": ["7.2"] },
    { "id": 10, "tasks": ["8.1"] },
    { "id": 11, "tasks": ["8.2", "8.3", "8.4"] },
    { "id": 12, "tasks": ["9.1", "9.2"] },
    { "id": 13, "tasks": ["9.3"] },
    { "id": 14, "tasks": ["9.4"] },
    { "id": 15, "tasks": ["10.1"] },
    { "id": 16, "tasks": ["10.2", "10.3"] },
    { "id": 17, "tasks": ["10.4"] },
    { "id": 18, "tasks": ["10.5"] },
    { "id": 19, "tasks": ["11.1"] },
    { "id": 20, "tasks": ["11.2", "11.3"] },
    { "id": 21, "tasks": ["11.4"] },
    { "id": 22, "tasks": ["12.1", "12.2", "12.3"] },
    { "id": 23, "tasks": ["12.4"] },
    { "id": 24, "tasks": ["12.5"] },
    { "id": 25, "tasks": ["13"] },
    { "id": 26, "tasks": ["14.1"] },
    { "id": 27, "tasks": ["14.2", "14.3", "14.4"] },
    { "id": 28, "tasks": ["15.1"] },
    { "id": 29, "tasks": ["15.2", "15.3"] },
    { "id": 30, "tasks": ["15.4", "15.5"] },
    { "id": 31, "tasks": ["15.6"] },
    { "id": 32, "tasks": ["16.1", "16.2"] },
    { "id": 33, "tasks": ["16.3"] },
    { "id": 34, "tasks": ["17"] }
  ]
}
```
