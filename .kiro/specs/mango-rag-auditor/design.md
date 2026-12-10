# Design Document

## Overview

The Mango RAG Test-Set Auditor is a multi-page Streamlit dashboard that provides statistical analysis and visualization tools to audit synthetic test sets generated for RAG (Retrieval-Augmented Generation) systems. The system addresses the core problem of determining whether synthetic evaluation questions are trustworthy for measuring retrieval performance.

### Architecture Principles

- **Separation of Concerns**: Clear boundaries between data management, statistical computation, visualization, and presentation
- **Stateless Computation**: All statistical functions are pure functions for testability
- **Progressive Disclosure**: Six-page workflow that builds understanding step by step
- **Data Flexibility**: Support both hardcoded example data and user-uploaded datasets
- **Offline-First**: Core functionality works without internet connectivity

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Streamlit Dashboard                     │
│  ┌────────────┬─────────────┬──────────────┬─────────────┐ │
│  │  Overview  │   Quality   │  Inflation   │  Coverage   │ │
│  │    Page    │  Audit Page │ Analysis Page│  Bias Page  │ │
│  └────────────┴─────────────┴──────────────┴─────────────┘ │
│  ┌─────────────┬──────────────────────────────────────────┐ │
│  │  Pipeline   │        Release Decision Page            │ │
│  │  Design Page│                                          │ │
│  └─────────────┴──────────────────────────────────────────┘ │
└───────────┬─────────────────────────────────────────────────┘
            │
            ├──► Data Manager (data.py)
            │    - Default data loading
            │    - CSV/JSON validation
            │    - Schema enforcement
            │
            ├──► Statistics Engine (utils.py)
            │    - Wilson intervals
            │    - Chi-square tests
            │    - Sample size estimation
            │    - Overlap metrics
            │    - Stratified allocation
            │
            ├──► Visualization Engine (utils.py)
            │    - Plotly chart templates
            │    - Color scheme constants
            │    - Chart configuration
            │
            └──► Export Manager (exports.py)
                 - PDF generation
                 - CSV export
                 - Markdown export
```

## Components and Interfaces

### Data Manager (`data.py`)

**Responsibilities:**
- Load and provide default hardcoded data from Tables 105.1, 105.2, 105.3
- Validate uploaded custom datasets against schema
- Convert between CSV/JSON and internal data structures
- Provide data access interface for all pages

## Data Models

**Pydantic schemas for validation:**

```python
class AuditFindings(BaseModel):
    good_questions: int = Field(ge=0)
    lexical_leakage: int = Field(ge=0)
    trivial_questions: int = Field(ge=0)
    unanswerable_ambiguous: int = Field(ge=0)
    wrong_reference_answer: int = Field(ge=0)
    
    @field_validator('*')
    def validate_sum(cls, v, info):
        # Custom validator to check sum equals sample size
        pass

class TopicDistribution(BaseModel):
    topic_name: str
    corpus_share: float = Field(ge=0, le=1)
    synthetic_share: float = Field(ge=0, le=1)
    real_share: float = Field(ge=0, le=1)

class RecallMetrics(BaseModel):
    all_synthetic: float = Field(ge=0, le=1)
    good_synthetic: float = Field(ge=0, le=1)
    real_questions: float = Field(ge=0, le=1)

class AuditData(BaseModel):
    findings: AuditFindings
    topics: List[TopicDistribution]
    recall: RecallMetrics
    synthetic_total: int = 600
    audit_sample_size: int = 120
    real_question_count: int = 40
```

**Default Data:**

```python
DEFAULT_FINDINGS = {
    "good_questions": 66,
    "lexical_leakage": 22,
    "trivial_questions": 14,
    "unanswerable_ambiguous": 9,
    "wrong_reference_answer": 9
}

DEFAULT_TOPICS = [
    {"topic_name": "Hot-water treatment", "corpus_share": 0.15, 
     "synthetic_share": 0.14, "real_share": 0.30},
    {"topic_name": "Residue limits by country", "corpus_share": 0.35,
     "synthetic_share": 0.38, "real_share": 0.25},
    {"topic_name": "Packhouse registration", "corpus_share": 0.20,
     "synthetic_share": 0.21, "real_share": 0.10},
    {"topic_name": "Phytosanitary certificate", "corpus_share": 0.10,
     "synthetic_share": 0.09, "real_share": 0.25},
    {"topic_name": "General background", "corpus_share": 0.20,
     "synthetic_share": 0.18, "real_share": 0.10}
]

DEFAULT_RECALL = {
    "all_synthetic": 0.91,
    "good_synthetic": 0.80,
    "real_questions": 0.72
}
```

**Validation Functions:**

```python
def validate_csv_upload(file) -> Tuple[bool, Optional[AuditData], Optional[str]]:
    """
    Validates CSV file structure and content.
    Returns: (success, data_object, error_message)
    """
    
def validate_json_upload(file) -> Tuple[bool, Optional[AuditData], Optional[str]]:
    """
    Validates JSON file structure and content.
    Returns: (success, data_object, error_message)
    """
```

### Statistics Engine (`utils.py`)

**Core Statistical Functions:**

```python
def wilson_interval(
    p: float, 
    n: int, 
    confidence: float = 0.95
) -> Tuple[float, float, dict]:
    """
    Calculate Wilson score confidence interval for a proportion.
    
    Args:
        p: Observed proportion (0 to 1)
        n: Sample size
        confidence: Confidence level (0.80 to 0.999)
    
    Returns:
        (lower_bound, upper_bound, metadata)
        metadata contains: {
            'small_sample': bool (n < 30),
            'z_score': float,
            'method': 'wilson_score'
        }
    
    Formula:
        center = (p + z²/2n) / (1 + z²/n)
        margin = z * sqrt(p(1-p)/n + z²/4n²) / (1 + z²/n)
        lower = center - margin
        upper = center + margin
    """

def allocate(
    total: int, 
    shares: List[float]
) -> List[int]:
    """
    Allocate integer quotas using largest-remainder rounding.
    Ensures quotas sum exactly to total.
    
    Args:
        total: Total items to allocate
        shares: List of proportions (must sum to 1.0)
    
    Returns:
        List of integer quotas that sum exactly to total
    
    Algorithm:
        1. Compute exact quotas: quota[i] = total * shares[i]
        2. Assign floor(quota[i]) to each
        3. Distribute remainder to items with largest fractional parts
    """

def required_n(
    p: float, 
    margin: float, 
    confidence: float = 0.95
) -> int:
    """
    Calculate required sample size for proportion estimation.
    
    Args:
        p: Expected proportion
        margin: Desired margin of error (e.g., 0.05 for ±5%)
        confidence: Confidence level
    
    Returns:
        Required sample size (rounded up)
    
    Formula:
        n = z² * p(1-p) / e²
    """

def chi_square_vs_expected(
    observed_counts: List[int], 
    expected_shares: List[float]
) -> dict:
    """
    Perform chi-square goodness-of-fit test.
    
    Args:
        observed_counts: List of observed frequencies
        expected_shares: List of expected proportions
    
    Returns:
        {
            'chi_square': float,
            'df': int,
            'p_value': float,
            'expected_counts': List[float]
        }
    
    Formula:
        χ² = Σ (Oᵢ - Eᵢ)² / Eᵢ
        where Eᵢ = N * expected_shares[i]
    """

def overlap_metrics(
    question: str, 
    chunk: str
) -> dict:
    """
    Calculate lexical overlap between question and chunk.
    
    Args:
        question: Question text
        chunk: Chunk text
    
    Returns:
        {
            'word_overlap_pct': float (0 to 100),
            'longest_run': int (consecutive shared words),
            'shared_words': Set[str],
            'is_leaky': bool (overlap > 70%)
        }
    
    Algorithm:
        1. Tokenize and normalize (lowercase, remove punctuation)
        2. Calculate percentage of question words in chunk
        3. Find longest consecutive shared word sequence
    """
```

**Helper Functions:**

```python
def z_score_for_confidence(confidence: float) -> float:
    """Return z-score for given confidence level using scipy.stats.norm.ppf"""

def largest_remainder_method(values: List[float]) -> List[int]:
    """Implementation of largest-remainder rounding"""

def calculate_funnel_attrition(
    raw_volume: int,
    pass_rates: List[float]
) -> List[int]:
    """
    Calculate counts at each funnel stage.
    Returns list of counts after each filtering stage.
    """
```

### Visualization Engine (`utils.py`)

**Color Scheme Constants:**

```python
COLORS = {
    'good': '#10b981',          # green
    'defect_amber': '#f59e0b',  # amber
    'defect_red': '#ef4444',    # red
    'synthetic': '#3b82f6',     # blue
    'corpus': '#6b7280',        # grey
    'real': '#8b5cf6',          # purple
    'neutral': '#e5e7eb'        # light grey
}
```

**Chart Templates:**

```python
def create_donut_chart(
    labels: List[str],
    values: List[float],
    colors: List[str],
    title: str
) -> go.Figure:
    """Create a Plotly donut chart with hover tooltips"""

def create_waterfall_chart(
    stages: List[str],
    values: List[float],
    title: str
) -> go.Figure:
    """Create a Plotly waterfall chart showing recall progression"""

def create_error_bar_chart(
    categories: List[str],
    values: List[float],
    lower_bounds: List[float],
    upper_bounds: List[float],
    title: str
) -> go.Figure:
    """Create a Plotly error bar chart with confidence intervals"""

def create_grouped_bar_chart(
    topics: List[str],
    corpus_shares: List[float],
    synthetic_shares: List[float],
    real_shares: List[float],
    title: str
) -> go.Figure:
    """Create grouped bar chart for topic distribution comparison"""

def create_diverging_bar_chart(
    topics: List[str],
    differences: List[float],
    title: str
) -> go.Figure:
    """Create diverging bar chart for coverage differences"""

def create_funnel_chart(
    stages: List[str],
    counts: List[int],
    title: str
) -> go.Figure:
    """Create a Plotly funnel chart for pipeline simulation"""

def create_sample_size_curve(
    margins: List[float],
    sample_sizes: List[int],
    title: str
) -> go.Figure:
    """Create line chart showing sample size vs margin of error"""
```

**Chart Configuration:**

```python
DEFAULT_LAYOUT = {
    'height': 400,
    'margin': dict(l=50, r=50, t=50, b=50),
    'hovermode': 'closest',
    'showlegend': True
}

def apply_theme(fig: go.Figure) -> go.Figure:
    """Apply consistent theme to all charts"""
    fig.update_layout(**DEFAULT_LAYOUT)
    return fig
```

### Export Manager (`exports.py`)

**PDF Generation:**

```python
def generate_pdf_report(
    audit_data: AuditData,
    config: dict,
    charts: dict
) -> bytes:
    """
    Generate complete PDF audit report.
    
    Args:
        audit_data: Current audit data
        config: Global settings
        charts: Dictionary of Plotly figures keyed by page
    
    Returns:
        PDF file as bytes
    
    Implementation:
        1. Convert Plotly charts to PNG using kaleido
        2. Generate HTML with charts embedded
        3. Convert HTML to PDF using WeasyPrint
        4. Include timestamp and configuration
    """

def export_csv(data: pd.DataFrame, filename: str) -> str:
    """Export DataFrame to CSV string"""

def export_markdown(content: str, metadata: dict) -> str:
    """Export markdown with YAML frontmatter"""
```

**Export Templates:**

```python
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; }}
        .page {{ page-break-after: always; }}
        h1 {{ color: #1f2937; }}
        .metric {{ display: inline-block; padding: 1em; }}
    </style>
</head>
<body>
    {content}
</body>
</html>
"""

RELEASE_DECISION_TEMPLATE = """
---
title: Release Decision
date: {timestamp}
confidence_level: {confidence}
---

# Release Decision

## Summary
{decision}

## Sample Size Analysis
{sample_size_rationale}

## Next Steps
{next_steps}
"""
```

## Page Specifications

### Page 1: Overview (`pages/1_overview.py`)

**Purpose:** Executive summary of audit problem and key metrics

**Layout:**

```
┌──────────────────────────────────────────────────────┐
│ ⚠️  Do not release on the 0.91                       │
└──────────────────────────────────────────────────────┘

┌──────────┬──────────┬──────────┬──────────┐
│Synthetic │  Good    │  Real    │Inflation │
│  0.91    │  0.80    │  0.72    │  0.19    │
└──────────┴──────────┴──────────┴──────────┘

Problem Summary
[Text describing synthetic test-set audit context]

Tasks Overview
┌─────────┬─────────────────────────────────────┐
│Task 1   │ Quality audit and usable estimate   │
│Task 2   │ Inflation analysis                  │
│Task 3   │ Coverage bias detection             │
│Task 4   │ Generation pipeline design          │
│Task 5   │ Release decision                    │
└─────────┴─────────────────────────────────────┘

[Download PDF Report Button]
```

**Implementation:**

```python
def render_overview_page(audit_data: AuditData, config: dict):
    st.warning("⚠️ Do not release on the 0.91")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Synthetic Recall@5", f"{audit_data.recall.all_synthetic:.2f}")
    with col2:
        st.metric("Good Synthetic", f"{audit_data.recall.good_synthetic:.2f}")
    with col3:
        st.metric("Real Questions", f"{audit_data.recall.real_questions:.2f}")
    with col4:
        inflation = audit_data.recall.all_synthetic - audit_data.recall.real_questions
        st.metric("Inflation Gap", f"{inflation:.2f}")
    
    st.markdown("## Problem Summary")
    st.write(PROBLEM_SUMMARY_TEXT)
    
    st.markdown("## Tasks Overview")
    st.table(TASKS_TABLE)
    
    if st.button("📥 Download PDF Report"):
        pdf_bytes = generate_pdf_report(audit_data, config, {})
        st.download_button("Download", pdf_bytes, "audit_report.pdf")
```

### Page 2: Quality Audit (`pages/2_quality_audit.py`)

**Purpose:** Breakdown of audit findings and usable question estimation

**Key Components:**

1. **Editable Findings Table**
   - Five finding categories with counts
   - Real-time validation of sum
   - Computed percentage shares

2. **Quality Breakdown Chart**
   - Donut chart: good (green) vs defects (amber/red)

3. **Usable vs Unusable Chart**
   - Stacked bar showing 600-question split

4. **Scaled Defects Table**
   - Each defect type scaled to 600 questions

5. **Usable Estimate Card**
   - Point estimate with Wilson CI
   - Formula display

**Statistical Calculations:**

```python
def calculate_quality_metrics(findings: AuditFindings, config: dict) -> dict:
    total = sum(findings.dict().values())
    good_pct = findings.good_questions / total
    
    usable_estimate = good_pct * config['synthetic_total']
    ci_lower, ci_upper, metadata = wilson_interval(
        good_pct, 
        config['audit_sample_size'],
        config['confidence_level']
    )
    
    return {
        'usable_estimate': usable_estimate,
        'ci_lower': ci_lower * config['synthetic_total'],
        'ci_upper': ci_upper * config['synthetic_total'],
        'shares': {k: v/total for k, v in findings.dict().items()},
        'scaled_defects': {k: (v/total) * config['synthetic_total'] 
                          for k, v in findings.dict().items()}
    }
```

### Page 3: Inflation Analysis (`pages/3_inflation_analysis.py`)

**Purpose:** Explain why synthetic recall is inflated

**Key Components:**

1. **Waterfall Chart**
   - 0.91 → -0.11 (defects) → 0.80 → -0.08 (real shift) → 0.72

2. **Error Bar Chart**
   - Three bars with Wilson CIs for n=600, 66, 40

3. **Leakage Demo Panel**
   - Dropdown: select chunk (1-10)
   - Dropdown: select preset question
   - Metrics display: overlap %, longest run, TF-IDF rank
   - Visual highlighting: red if overlap > 70%

4. **Explanation Panels**
   - How leakage inflates metrics
   - Reasons for 0.80 to 0.72 gap

**Hardcoded Demo Data:**

```python
DEMO_CHUNKS = [
    {
        "id": 1,
        "topic": "Hot-water treatment",
        "text": "All mangoes for export to the USA must undergo hot-water treatment at 46.1°C for 90 minutes to eliminate fruit fly larvae."
    },
    {
        "id": 2,
        "topic": "Residue limits",
        "text": "The European Union sets maximum residue limits (MRLs) for pesticides. For mangoes, the MRL for cypermethrin is 0.5 mg/kg."
    },
    # ... 8 more chunks
]

DEMO_QUESTIONS = {
    1: [
        {
            "text": "What temperature must mangoes undergo hot-water treatment at for export to the USA?",
            "type": "leaky",
            "gold_rank": 1
        },
        {
            "text": "What is the temperature?",
            "type": "trivial",
            "gold_rank": 1
        },
        {
            "text": "How do we kill the fruit fly in mangoes for US market?",
            "type": "realistic",
            "gold_rank": 3
        }
    ],
    # ... questions for other chunks
}
```

### Page 4: Coverage Bias (`pages/4_coverage_bias.py`)

**Purpose:** Compare topic distributions and design stratified sampling

**Key Components:**

1. **Coverage Table**
   - Columns: Topic, Corpus %, Synthetic %, Real %, Difference
   - Color coding: negative differences (red), positive (amber)

2. **Grouped Bar Chart**
   - Three bars per topic: corpus, synthetic, real

3. **Diverging Bar Chart**
   - Horizontal bars showing synthetic - real difference

4. **Chi-Square Test Results**
   - Test statistic, df, p-value
   - Interpretation text

5. **Stratified Allocation Planner**
   - Slider: test-set size (50-1000, default 300)
   - Output table: questions per topic
   - Bar chart of allocation
   - Warning if any topic < 30
   - CSV download button

**Statistical Calculations:**

```python
def calculate_coverage_metrics(topics: List[TopicDistribution], real_counts: List[int]) -> dict:
    differences = [t.synthetic_share - t.real_share for t in topics]
    
    chi_result = chi_square_vs_expected(
        real_counts,
        [t.synthetic_share for t in topics]
    )
    
    return {
        'differences': differences,
        'chi_square': chi_result,
        'under_represented': [t.topic_name for t, d in zip(topics, differences) if d < -0.05],
        'over_represented': [t.topic_name for t, d in zip(topics, differences) if d > 0.05]
    }

def allocate_stratified(total: int, topics: List[TopicDistribution]) -> pd.DataFrame:
    real_shares = [t.real_share for t in topics]
    allocations = allocate(total, real_shares)
    
    return pd.DataFrame({
        'Topic': [t.topic_name for t in topics],
        'Real Share': real_shares,
        'Allocation': allocations,
        'Warning': ['⚠️ Below 30' if a < 30 else '✓' for a in allocations]
    })
```

### Page 5: Generation Pipeline (`pages/5_pipeline_design.py`)

**Purpose:** Recommend pipeline for generating trustworthy synthetic questions

**Key Components:**

1. **Pipeline Flowchart**
   - Graphviz diagram of 7 stages
   - Loop from refresh back to quotas

2. **Stage Expanders**
   - Seven st.expander components
   - Detailed description in each
   - Generation prompt in code block

3. **Funnel Simulator**
   - Sliders: raw volume, 4 pass rates
   - Funnel chart showing attrition
   - "Raw needed" calculation
   - Red flag if final < target

4. **Sample Questions Table**
   - 8 illustrative questions
   - Columns: Language, Type, Overlap, Answerable, Decision

**Pipeline Stages:**

```python
PIPELINE_STAGES = {
    'quotas': {
        'title': 'Set Topic Quotas',
        'description': 'Allocate target question counts per topic based on real usage distribution, not corpus distribution.'
    },
    'seeds': {
        'title': 'Create Seed Questions',
        'description': 'Write 3-5 realistic questions per topic in authentic grower phrasing, including Marathi-English mixing.'
    },
    'generate': {
        'title': 'Generate Questions',
        'description': 'Use LLM with prompt emphasizing realistic phrasing, multi-step questions, and varied difficulty.',
        'prompt': GENERATION_PROMPT_TEMPLATE
    },
    'filter': {
        'title': 'Apply Filters',
        'description': 'Remove questions with >50% word overlap, trivial questions (answer in first sentence), unanswerable questions, and near-duplicates.'
    },
    'review': {
        'title': 'Expert Review',
        'description': 'Sample 10% for expert review, adjust filters based on findings.'
    },
    'freeze': {
        'title': 'Freeze Test Set',
        'description': 'Lock the test set version, track in git, never train on these questions.'
    },
    'refresh': {
        'title': 'Refresh from Logs',
        'description': 'Every 6 months, inject real logged questions, re-balance topics, repeat pipeline.'
    }
}

GENERATION_PROMPT_TEMPLATE = """
You are a mango grower from Ratnagiri asking questions about export rules.

Topic: {topic}
Seed question: {seed}

Generate 5 realistic questions about this topic:
- Use natural phrasing that a grower would use
- Mix English and Marathi terms when appropriate
- Include multi-step questions that require connecting information
- Avoid copying exact phrases from the documentation
- Vary difficulty from basic to complex

Questions:
"""
```

**Funnel Calculations:**

```python
def simulate_funnel(raw_volume: int, pass_rates: dict) -> dict:
    stages = ['Raw', 'Overlap Filter', 'Triviality Check', 
              'Answerability Check', 'Deduplication', 'Final']
    
    counts = [raw_volume]
    for pass_rate in pass_rates.values():
        counts.append(int(counts[-1] * pass_rate))
    
    target = st.session_state.config['test_set_size']
    final_count = counts[-1]
    
    # Calculate raw needed to hit target
    product_of_rates = np.prod(list(pass_rates.values()))
    raw_needed = int(np.ceil(target / product_of_rates))
    
    return {
        'stages': stages,
        'counts': counts,
        'final_count': final_count,
        'target': target,
        'raw_needed': raw_needed,
        'shortfall': max(0, target - final_count)
    }
```

### Page 6: Release Decision (`pages/6_release_decision.py`)

**Purpose:** Determine sample size requirements and release readiness

**Key Components:**

1. **Sample Size Calculator**
   - Inputs: expected recall, margin, confidence
   - Output: required n
   - Table: n for ±10%, ±7%, ±5%
   - Curve: n vs margin

2. **Per-Topic Floor Calculation**
   - Smallest real share: 10%
   - Minimum per topic: 30
   - Floor calculation: 30 / 0.10 = 300

3. **Release Gate Check**
   - Inputs: target recall, current recall, n
   - Wilson CI calculation
   - Status badge: Hold/Approve
   - Logic: CI lower bound must exceed target

4. **Release Decision Note**
   - Prefilled text area
   - Markdown format
   - Download button

**Sample Size Calculation:**

```python
def sample_size_analysis(expected_recall: float, margins: List[float], confidence: float) -> pd.DataFrame:
    rows = []
    for margin in margins:
        n = required_n(expected_recall, margin, confidence)
        rows.append({
            'Margin': f"±{margin*100:.0f}%",
            'Required N': n,
            'Width': f"{2*margin*100:.0f}%"
        })
    return pd.DataFrame(rows)

def release_gate_check(target: float, current: float, n: int, confidence: float) -> dict:
    ci_lower, ci_upper, metadata = wilson_interval(current, n, confidence)
    
    meets_target = ci_lower >= target
    status = "Release Approved" if meets_target else "Hold Release"
    reason = f"CI lower bound ({ci_lower:.3f}) {'meets' if meets_target else 'below'} target ({target:.3f})"
    
    return {
        'status': status,
        'meets_target': meets_target,
        'ci_lower': ci_lower,
        'ci_upper': ci_upper,
        'reason': reason,
        'evidence_strength': 'strong' if n >= 100 else 'weak'
    }
```

## State Management

### Session State Schema

```python
# Initialize in app.py
if 'config' not in st.session_state:
    st.session_state.config = {
        'synthetic_total': 600,
        'audit_sample_size': 120,
        'test_set_size': 300,
        'confidence_level': 0.95,
        'real_question_count': 40
    }

if 'data' not in st.session_state:
    st.session_state.data = load_default_data()

if 'custom_data_loaded' not in st.session_state:
    st.session_state.custom_data_loaded = False

if 'edited_findings' not in st.session_state:
    st.session_state.edited_findings = None
```

### State Update Patterns

```python
# Pattern 1: Config updates propagate automatically
def update_config(key: str, value: Any):
    st.session_state.config[key] = value
    # All pages use st.session_state.config, so updates are immediate

# Pattern 2: Data upload replaces entire data object
def handle_data_upload(uploaded_file):
    success, audit_data, error = validate_upload(uploaded_file)
    if success:
        st.session_state.data = audit_data
        st.session_state.custom_data_loaded = True
    else:
        st.error(error)

# Pattern 3: Page-specific edits stored separately, merged on calculation
def handle_findings_edit(edited_df):
    st.session_state.edited_findings = edited_df
    # Calculations check edited_findings first, fall back to data.findings
```

### Data Flow

```
User Interaction
       ↓
  Update State
       ↓
  Reactive Rerun
       ↓
Pages Re-render with New State
       ↓
Calculations Use Current State
       ↓
Charts Generated from Results
```

## File Structure

```
mango-rag-auditor/
├── app.py                      # Main entry point, navigation setup
├── requirements.txt            # Python dependencies
├── README.md                   # Installation and usage
├── Dockerfile                  # Container configuration
├── .streamlit/
│   └── config.toml            # Streamlit configuration
├── data.py                     # Data models and default data
├── utils.py                    # Statistics and visualization functions
├── exports.py                  # PDF, CSV, Markdown export functions
├── pages/
│   ├── 1_overview.py
│   ├── 2_quality_audit.py
│   ├── 3_inflation_analysis.py
│   ├── 4_coverage_bias.py
│   ├── 5_pipeline_design.py
│   └── 6_release_decision.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py            # Pytest fixtures
│   ├── test_data.py           # Data validation tests
│   ├── test_utils.py          # Statistics function tests
│   ├── test_exports.py        # Export function tests
│   └── test_pages.py          # Page rendering integration tests
└── assets/
    ├── demo_chunks.json       # Hardcoded leakage demo data
    └── styles.css             # Custom CSS (if needed)
```

## Main Entry Point

### Application Setup (`app.py`)

```python
import streamlit as st
from data import load_default_data, validate_csv_upload, validate_json_upload

# Page configuration
st.set_page_config(
    page_title="Mango RAG Test-Set Auditor",
    page_icon="🥭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'config' not in st.session_state:
    st.session_state.config = {
        'synthetic_total': 600,
        'audit_sample_size': 120,
        'test_set_size': 300,
        'confidence_level': 0.95,
        'real_question_count': 40
    }

if 'data' not in st.session_state:
    st.session_state.data = load_default_data()

if 'custom_data_loaded' not in st.session_state:
    st.session_state.custom_data_loaded = False

# Sidebar - Global Settings
st.sidebar.title("🥭 Mango RAG Auditor")

st.sidebar.markdown("### Global Settings")

st.session_state.config['synthetic_total'] = st.sidebar.number_input(
    "Synthetic Total",
    min_value=100,
    max_value=10000,
    value=st.session_state.config['synthetic_total'],
    step=50
)

st.session_state.config['audit_sample_size'] = st.sidebar.number_input(
    "Audit Sample Size",
    min_value=30,
    max_value=1000,
    value=st.session_state.config['audit_sample_size'],
    step=10
)

st.session_state.config['test_set_size'] = st.sidebar.number_input(
    "Target Test-Set Size",
    min_value=50,
    max_value=1000,
    value=st.session_state.config['test_set_size'],
    step=50
)

st.session_state.config['confidence_level'] = st.sidebar.slider(
    "Confidence Level",
    min_value=0.80,
    max_value=0.999,
    value=st.session_state.config['confidence_level'],
    step=0.01,
    format="%.2f"
)

# Data Upload
st.sidebar.markdown("### Data Source")

if st.session_state.custom_data_loaded:
    st.sidebar.success("✓ Custom data loaded")
    if st.sidebar.button("Reset to Default Data"):
        st.session_state.data = load_default_data()
        st.session_state.custom_data_loaded = False
        st.rerun()
else:
    st.sidebar.info("Using default example data")

uploaded_file = st.sidebar.file_uploader(
    "Upload Custom Data",
    type=['csv', 'json'],
    help="Upload CSV or JSON with audit findings and topic distributions"
)

if uploaded_file is not None:
    file_type = uploaded_file.name.split('.')[-1]
    if file_type == 'csv':
        success, data, error = validate_csv_upload(uploaded_file)
    else:
        success, data, error = validate_json_upload(uploaded_file)
    
    if success:
        st.session_state.data = data
        st.session_state.custom_data_loaded = True
        st.sidebar.success("✓ Data uploaded successfully")
        st.rerun()
    else:
        st.sidebar.error(f"Upload failed: {error}")

# Navigation
page = st.sidebar.radio(
    "Navigate",
    [
        "Overview",
        "Quality Audit",
        "Inflation Analysis",
        "Coverage Bias",
        "Pipeline Design",
        "Release Decision"
    ],
    index=0
)

# Route to appropriate page
if page == "Overview":
    from pages import overview
    overview.render(st.session_state.data, st.session_state.config)
elif page == "Quality Audit":
    from pages import quality_audit
    quality_audit.render(st.session_state.data, st.session_state.config)
elif page == "Inflation Analysis":
    from pages import inflation_analysis
    inflation_analysis.render(st.session_state.data, st.session_state.config)
elif page == "Coverage Bias":
    from pages import coverage_bias
    coverage_bias.render(st.session_state.data, st.session_state.config)
elif page == "Pipeline Design":
    from pages import pipeline_design
    pipeline_design.render(st.session_state.data, st.session_state.config)
elif page == "Release Decision":
    from pages import release_decision
    release_decision.render(st.session_state.data, st.session_state.config)
```

## Testing Strategy

### Unit Tests for Statistics Engine

```python
# tests/test_utils.py
import pytest
from utils import wilson_interval, allocate, required_n, chi_square_vs_expected, overlap_metrics

class TestWilsonInterval:
    def test_wilson_interval_basic(self):
        """Test Wilson interval calculation for typical values"""
        lower, upper, meta = wilson_interval(0.5, 100, 0.95)
        assert 0.40 < lower < 0.45
        assert 0.55 < upper < 0.60
    
    def test_wilson_interval_extreme_p(self):
        """Test Wilson interval at extreme proportions"""
        lower, upper, _ = wilson_interval(0.0, 100, 0.95)
        assert lower == 0.0
        assert upper > 0.0
        
        lower, upper, _ = wilson_interval(1.0, 100, 0.95)
        assert lower < 1.0
        assert upper == 1.0
    
    def test_wilson_interval_small_n(self):
        """Test Wilson interval with small sample size"""
        lower, upper, meta = wilson_interval(0.5, 20, 0.95)
        assert meta['small_sample'] == True
        assert upper - lower > 0.3  # Wide interval

class TestAllocate:
    def test_allocate_sums_to_total(self):
        """Test that allocation sums exactly to total"""
        total = 300
        shares = [0.3, 0.25, 0.1, 0.25, 0.1]
        allocations = allocate(total, shares)
        assert sum(allocations) == total
    
    def test_allocate_respects_proportions(self):
        """Test that allocation is roughly proportional"""
        total = 1000
        shares = [0.5, 0.3, 0.2]
        allocations = allocate(total, shares)
        assert 480 <= allocations[0] <= 520
        assert 280 <= allocations[1] <= 320
        assert 180 <= allocations[2] <= 220

class TestOverlapMetrics:
    def test_overlap_exact_copy(self):
        """Test that exact copy has 100% overlap"""
        chunk = "The mango must be treated at 46 degrees."
        question = "The mango must be treated at 46 degrees?"
        result = overlap_metrics(question, chunk)
        assert result['word_overlap_pct'] > 90
        assert result['is_leaky'] == True
    
    def test_overlap_no_shared_words(self):
        """Test that unrelated texts have 0% overlap"""
        chunk = "Export regulations require documentation."
        question = "How much water?"
        result = overlap_metrics(question, chunk)
        assert result['word_overlap_pct'] == 0
        assert result['longest_run'] == 0
```

### Integration Tests for Pages

```python
# tests/test_pages.py
import pytest
from streamlit.testing.v1 import AppTest

def test_overview_page_renders():
    """Test that overview page renders without errors"""
    at = AppTest.from_file("pages/1_overview.py")
    at.run()
    assert not at.exception
    assert len(at.metric) == 4  # Four metric cards

def test_quality_audit_validation():
    """Test that quality audit validates sum correctly"""
    at = AppTest.from_file("pages/2_quality_audit.py")
    at.run()
    
    # Edit counts to invalid sum
    at.data_editor[0].edit_cell(row=0, column='count', value=100)
    at.run()
    
    assert len(at.error) > 0  # Should show error

def test_data_upload_csv(tmp_path):
    """Test uploading valid CSV data"""
    # Create temporary CSV
    csv_path = tmp_path / "test_data.csv"
    csv_path.write_text("""
finding,count
good_questions,70
lexical_leakage,20
trivial_questions,10
unanswerable_ambiguous,10
wrong_reference_answer,10
""")
    
    at = AppTest.from_file("app.py")
    at.file_uploader[0].upload(str(csv_path))
    at.run()
    
    assert at.session_state.custom_data_loaded == True
```

### Property-Based Tests

```python
# tests/test_properties.py
from hypothesis import given, strategies as st
from utils import allocate, wilson_interval

@given(
    total=st.integers(min_value=50, max_value=1000),
    shares=st.lists(
        st.floats(min_value=0.01, max_value=0.5),
        min_size=3,
        max_size=10
    )
)
def test_allocate_always_sums_to_total(total, shares):
    """Property: allocation always sums exactly to total"""
    # Normalize shares to sum to 1.0
    total_share = sum(shares)
    normalized = [s / total_share for s in shares]
    
    allocations = allocate(total, normalized)
    assert sum(allocations) == total

@given(
    p=st.floats(min_value=0.0, max_value=1.0),
    n=st.integers(min_value=30, max_value=1000),
    conf=st.floats(min_value=0.80, max_value=0.99)
)
def test_wilson_interval_contains_true_proportion(p, n, conf):
    """Property: Wilson interval has correct coverage"""
    lower, upper, _ = wilson_interval(p, n, conf)
    
    # Interval should be valid
    assert 0 <= lower <= p <= upper <= 1
    
    # Interval should not be degenerate
    assert upper > lower or (p == 0 or p == 1)
```

## Deployment Configuration

### Requirements File

```
# requirements.txt
streamlit==1.31.0
pandas==2.2.0
numpy==1.26.3
plotly==5.18.0
scipy==1.12.0
scikit-learn==1.4.0
pydantic==2.6.0
weasyprint==60.2
kaleido==0.2.1
pytest==7.4.4
hypothesis==6.98.0
```

### Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for WeasyPrint
RUN apt-get update && apt-get install -y \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libcairo2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### Streamlit Cloud Config

```toml
# .streamlit/config.toml
[theme]
primaryColor = "#10b981"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f3f4f6"
textColor = "#1f2937"
font = "sans serif"

[server]
maxUploadSize = 10

[browser]
gatherUsageStats = false
```

## Error Handling

### Data Validation Errors

```python
class DataValidationError(Exception):
    """Custom exception for data validation failures"""
    pass

def validate_audit_findings(findings: dict, sample_size: int) -> Tuple[bool, Optional[str]]:
    """
    Validate audit findings data.
    Returns (is_valid, error_message)
    """
    required_fields = ['good_questions', 'lexical_leakage', 'trivial_questions',
                      'unanswerable_ambiguous', 'wrong_reference_answer']
    
    # Check required fields
    missing = [f for f in required_fields if f not in findings]
    if missing:
        return False, f"Missing required fields: {', '.join(missing)}"
    
    # Check non-negative
    negative = [f for f in required_fields if findings[f] < 0]
    if negative:
        return False, f"Negative values not allowed: {', '.join(negative)}"
    
    # Check sum
    total = sum(findings[f] for f in required_fields)
    if total != sample_size:
        return False, f"Counts sum to {total}, expected {sample_size}"
    
    return True, None
```

### Calculation Errors

```python
def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safe division with default for zero denominator"""
    return numerator / denominator if denominator != 0 else default

@st.cache_data
def calculate_with_error_handling(func, *args, **kwargs):
    """Wrapper for calculations that may fail"""
    try:
        return func(*args, **kwargs)
    except ZeroDivisionError:
        st.error("Cannot calculate: division by zero")
        return None
    except ValueError as e:
        st.error(f"Invalid input: {str(e)}")
        return None
    except Exception as e:
        st.error(f"Calculation error: {str(e)}")
        return None
```

### Export Errors

```python
def generate_pdf_with_fallback(audit_data, config, charts):
    """Generate PDF with fallback to HTML if PDF fails"""
    try:
        return generate_pdf_report(audit_data, config, charts)
    except ImportError:
        st.warning("PDF generation unavailable. Downloading HTML instead.")
        return generate_html_report(audit_data, config, charts)
    except Exception as e:
        st.error(f"Export failed: {str(e)}")
        st.info("Try downloading individual sections as CSV")
        return None
```

## Performance Optimizations

### Caching Strategy

```python
# Cache data loading
@st.cache_data
def load_default_data() -> AuditData:
    """Load default data (cached)"""
    return AuditData(
        findings=AuditFindings(**DEFAULT_FINDINGS),
        topics=[TopicDistribution(**t) for t in DEFAULT_TOPICS],
        recall=RecallMetrics(**DEFAULT_RECALL)
    )

# Cache expensive calculations
@st.cache_data
def calculate_all_metrics(audit_data: AuditData, config: dict) -> dict:
    """Calculate all metrics for current data (cached by input hash)"""
    return {
        'quality': calculate_quality_metrics(audit_data.findings, config),
        'coverage': calculate_coverage_metrics(audit_data.topics, config),
        'sample_size': calculate_sample_size_requirements(config)
    }

# Cache chart generation
@st.cache_data
def create_all_charts(metrics: dict) -> dict:
    """Generate all charts (cached by metrics hash)"""
    return {
        'quality_donut': create_donut_chart(...),
        'waterfall': create_waterfall_chart(...),
        # ... other charts
    }
```

### Lazy Loading

```python
def render_page_with_lazy_charts(audit_data, config):
    """Render page with on-demand chart generation"""
    
    # Always show key metrics
    display_metrics(audit_data)
    
    # Generate charts only when expanded
    with st.expander("📊 Detailed Charts", expanded=False):
        if st.button("Generate Charts"):
            charts = create_all_charts(audit_data, config)
            for name, chart in charts.items():
                st.plotly_chart(chart, use_container_width=True)
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Session state preservation across navigation

For any session state data and any sequence of page navigations, the session state data should remain unchanged after completing the navigation sequence.

**Validates: Requirements 1.4, 1.5**

### Property 2: Global settings propagation

For any valid global setting value change, all dependent calculations across all pages should update to reflect the new setting value.

**Validates: Requirements 1.7**

### Property 3: Data validation completeness

For any uploaded dataset structure, the data validation should correctly identify all missing required fields and all invalid numeric values.

**Validates: Requirements 2.3, 2.4, 2.5**

### Property 4: Valid data acceptance

For any dataset that contains all required fields with valid numeric values, the data manager should accept the upload and use that data for all subsequent calculations.

**Validates: Requirements 2.6**

### Property 5: Data reset round-trip

For any uploaded custom dataset, performing a reset operation should restore the system to the default data state, and subsequent calculations should match the default data calculations.

**Validates: Requirements 2.7**

### Property 6: Finding count sum validation

For any set of audit finding counts, the validation should accept the counts if and only if they sum exactly to the configured audit sample size.

**Validates: Requirements 4.2, 4.3**

### Property 7: Percentage calculation correctness

For any valid distribution of audit finding counts, the calculated percentage shares should sum to 100% and each individual percentage should equal (count / total) × 100.

**Validates: Requirements 4.4**

### Property 8: Usable estimate formula application

For any valid audit findings and configuration, the usable estimate should equal (good_questions_count / audit_sample_size) × synthetic_total.

**Validates: Requirements 4.5**

### Property 9: Wilson interval bounds validity

For any proportion p, sample size n ≥ 1, and confidence level c in [0.80, 0.999], the Wilson confidence interval should satisfy: 0 ≤ lower ≤ p ≤ upper ≤ 1 and upper > lower (unless p = 0 or p = 1).

**Validates: Requirements 4.6, 9.1**

### Property 10: Stratified allocation sum preservation

For any total test-set size and any set of topic proportions that sum to 1.0, the allocated question counts should sum exactly to the total test-set size.

**Validates: Requirements 6.8, 9.5**

### Property 11: Chi-square calculation correctness

For any observed count distribution and expected proportion distribution, the chi-square test statistic should equal Σ(Oᵢ - Eᵢ)² / Eᵢ where Eᵢ = N × expected_proportion[i].

**Validates: Requirements 6.5, 9.3**

### Property 12: Sample size formula application

For any expected proportion p, margin of error e, and confidence level c, the required sample size should equal ⌈z² × p(1-p) / e²⌉ where z is the z-score for confidence level c.

**Validates: Requirements 8.2, 9.4**

### Property 13: Overlap metric bounds

For any question string and any chunk string, the word overlap percentage should be in [0, 100], and the longest consecutive word run should be ≥ 0 and ≤ min(len(question_words), len(chunk_words)).

**Validates: Requirements 9.7, 16.3, 16.4**

### Property 14: Funnel attrition monotonicity

For any raw volume and any sequence of pass rates in (0, 1], the counts at each funnel stage should form a non-increasing sequence: raw ≥ stage1 ≥ stage2 ≥ ... ≥ final.

**Validates: Requirements 7.5, 7.7**

### Property 15: Confidence level support range

For any confidence level c in [0.80, 0.999], all statistical calculations that accept a confidence parameter should complete without errors and produce valid results.

**Validates: Requirements 9.2**

### Property 16: Export generation for valid states

For any valid dashboard state (valid audit data and valid configuration), all export functions should successfully generate output files in the specified format without errors.

**Validates: Requirements 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7**

### Property 17: Page rendering performance

For any valid dashboard state and any page navigation, the page should complete rendering within 2 seconds.

**Validates: Requirements 14.1**

### Property 18: Calculation update performance

For any slider adjustment or value edit and any dependent calculations, the calculations should complete and UI should update within 1 second.

**Validates: Requirements 14.2**

### Property 19: Error message display for invalid uploads

For any uploaded dataset that fails validation, the system should display an error message describing the specific validation failure and should not modify the current data state.

**Validates: Requirements 15.1**

### Property 20: Validation error display for invalid edits

For any user edit that produces invalid state (such as finding counts that don't sum correctly), the system should display an inline validation error and should not use the invalid values in calculations.

**Validates: Requirements 15.2**

## Implementation Notes

### Code Style Guidelines

- **PEP 8 Compliance**: All Python code follows PEP 8 style guidelines
- **Type Hints**: All functions include type hints for parameters and return values
- **Docstrings**: All public functions include docstrings in Google style format
- **Constants**: Magic numbers replaced with named constants
- **DRY Principle**: Repeated logic extracted into reusable functions

### Dependency Management

```python
# Pin major and minor versions for stability
# Allow patch updates for security fixes
streamlit>=1.31.0,<1.32.0
pandas>=2.2.0,<2.3.0
# ... etc
```

### Development Workflow

1. **Local Development**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```

2. **Testing**
   ```bash
   pytest tests/ -v --cov=. --cov-report=html
   ```

3. **Deployment**
   ```bash
   docker build -t mango-rag-auditor .
   docker run -p 8501:8501 mango-rag-auditor
   ```

### Future Enhancements

- **Multi-language support**: Interface localization for Marathi
- **Batch upload**: Process multiple test sets in one session
- **Comparison mode**: Side-by-side comparison of two test sets
- **API mode**: REST API for programmatic access
- **Real-time collaboration**: Multi-user editing with conflict resolution
- **Integration with RAG systems**: Direct connection to retrieve metrics
- **Advanced filtering**: Custom filters for question quality in pipeline simulator
- **A/B testing**: Compare two generation pipelines statistically

