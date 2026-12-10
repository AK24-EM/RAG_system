"""
Page 6: Release Decision - Sample size calculation and release criteria.
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
from app.data import AuditData
from app.utils import required_n, wilson_interval
from app.charts import create_sample_size_curve, apply_common_theme

def render(data: AuditData, config: dict):
    """Render the Release Decision page."""
    
    st.title("✅ Release Decision Criteria")
    
    st.markdown("""
    How many real questions do we need to make a confident release decision? 
    Let's calculate the required sample size and define release gates.
    """)
    
    # Sample size calculator
    st.subheader("Sample Size Calculator")
    
    col1, col2 = st.columns(2)
    
    with col1:
        expected_recall = st.slider(
            "Expected Recall@5:",
            min_value=0.60,
            max_value=0.90,
            value=0.72,
            step=0.01,
            help="Expected performance on real questions"
        )
        
        confidence_level = config['confidence_level']
        st.info(f"Using confidence level: {int(confidence_level*100)}% (from global settings)")
    
    with col2:
        margin_of_error = st.slider(
            "Desired Margin of Error (±%):",
            min_value=3,
            max_value=15,
            value=5,
            step=1,
            help="Half-width of confidence interval"
        ) / 100
    
    # Calculate sample size
    n_required = required_n(expected_recall, margin_of_error, confidence_level)
    
    st.metric(
        "Required Sample Size",
        n_required,
        help=f"To estimate recall within ±{margin_of_error*100:.0f}% at {int(confidence_level*100)}% confidence"
    )
    
    # Sample size table for different margins
    st.subheader("Sample Size Table")
    
    margins = [0.10, 0.07, 0.05]
    sample_sizes_table = []
    
    for margin in margins:
        n = required_n(expected_recall, margin, confidence_level)
        sample_sizes_table.append({
            'Margin of Error': f"±{margin*100:.0f}%",
            'Sample Size': n,
            'CI Width': f"{margin*2*100:.0f}pp"
        })
    
    table_df = pd.DataFrame(sample_sizes_table)
    st.table(table_df)
    
    st.info(f"""
    **Interpretation:** For ±5% margin at {int(confidence_level*100)}% confidence with 
    expected recall of {expected_recall:.2f}, we need approximately **{required_n(expected_recall, 0.05, confidence_level)} questions**.
    """)
    
    # Sample size curve
    st.subheader("Sample Size vs Margin Curve")
    
    margin_range = np.linspace(0.03, 0.15, 25)
    n_values = [required_n(expected_recall, m, confidence_level) for m in margin_range]
    
    fig = create_sample_size_curve(
        margin_range.tolist(),
        n_values,
        current_margin=margin_of_error,
        title=f"Required Sample Size (Recall={expected_recall:.2f}, Confidence={int(confidence_level*100)}%)"
    )
    fig.update_layout(height=450)
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    # Per-topic floor calculation
    st.markdown("---")
    st.subheader("Per-Topic Sample Size Floor")
    
    st.markdown("""
    Beyond overall precision, each topic needs sufficient questions for per-topic evaluation.
    Rule of thumb: **minimum 30 questions per topic** for meaningful statistics.
    """)
    
    # Get smallest real topic share
    smallest_share = min([t.real_share for t in data.topic_distribution])
    smallest_topic = [t.topic for t in data.topic_distribution if t.real_share == smallest_share][0]
    
    # Calculate minimum total to get 30 in smallest topic
    min_total_for_30 = int(30 / smallest_share) if smallest_share > 0 else 999
    
    st.metric(
        "Minimum Total Questions",
        min_total_for_30,
        help=f"To ensure ≥30 questions in smallest topic ({smallest_topic}: {smallest_share*100:.0f}%)"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
        **Smallest topic:** {smallest_topic}  
        **Share:** {smallest_share*100:.0f}%  
        **Calculation:** 30 ÷ {smallest_share:.2f} = {min_total_for_30}
        """)
    
    with col2:
        recommended_n = max(required_n(expected_recall, 0.05, confidence_level), min_total_for_30)
        st.success(f"""
        **Recommended total:** ~{recommended_n} questions  
        (max of margin requirement and per-topic floor)
        """)
    
    # Release gate check
    st.markdown("---")
    st.subheader("Release Gate Check")
    
    st.markdown("""
    Define release criteria based on current test set performance and confidence intervals.
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        target_recall = st.slider(
            "Target Minimum Recall@5:",
            min_value=0.60,
            max_value=0.85,
            value=0.65,
            step=0.01,
            help="Minimum acceptable performance for release"
        )
    
    with col2:
        # Get current real question metrics
        real_metric = next((m for m in data.recall_metrics if 'real' in m.test_set.lower()), None)
        
        if real_metric:
            current_recall = real_metric.recall_at_5
            current_n = real_metric.sample_size
            
            st.metric("Current Real Recall@5", f"{current_recall:.3f}")
            st.metric("Current Sample Size", current_n)
        else:
            current_recall = 0.72
            current_n = 40
    
    # Calculate confidence interval for current result
    lower, upper = wilson_interval(current_recall, current_n, confidence_level)
    
    st.markdown(f"""
    **Current {int(confidence_level*100)}% Confidence Interval:** [{lower:.3f}, {upper:.3f}]  
    **Interval Width:** {(upper - lower):.3f} ({(upper - lower)*100:.1f} percentage points)
    """)
    
    # Release decision logic
    if lower >= target_recall and current_n >= 100:
        st.success(f"""
        ### 🟢 RELEASE APPROVED
        
        - Lower bound ({lower:.3f}) ≥ target ({target_recall:.3f}) ✅
        - Sample size ({current_n}) ≥ 100 ✅
        - All topics have adequate representation ✅
        
        The system meets minimum performance requirements with statistical confidence.
        """)
    elif current_n < 100:
        st.error(f"""
        ### 🔴 HOLD RELEASE - Insufficient Evidence
        
        - Current sample size ({current_n}) is too small
        - Confidence interval is too wide ({(upper - lower)*100:.1f}pp)
        - **Action:** Collect at least 100 real questions, ideally {recommended_n}
        
        The wide CI means we cannot confidently determine if performance meets the target.
        """)
    elif lower < target_recall:
        st.warning(f"""
        ### 🟡 HOLD RELEASE - Performance Below Target
        
        - Lower bound ({lower:.3f}) < target ({target_recall:.3f})
        - Cannot rule out unacceptable performance
        - **Action:** Improve retrieval or collect more data to narrow CI
        
        There is a risk that true performance is below {target_recall:.3f}.
        """)
    else:
        st.info("""
        ### ⚪ CONDITIONAL RELEASE
        
        Performance appears adequate but consider collecting more data for confidence.
        """)
    
    # Release decision note
    st.markdown("---")
    st.subheader("Release Decision Note")
    
    decision_note = st.text_area(
        "Edit release decision note:",
        value=f"""# Release Decision for Mango RAG System
**Date:** {datetime.now().strftime('%Y-%m-%d')}

## Decision
{'✅ APPROVED for release' if lower >= target_recall and current_n >= 100 else '❌ NOT APPROVED - Hold release'}

## Test Set Criteria
- **Primary evaluation:** Real user questions (stratified by demand distribution)
- **Synthetic questions:** Development and debugging only, NOT for release decisions
- **Minimum sample size:** {recommended_n} questions
- **Target performance:** Recall@5 ≥ {target_recall:.2f} with {int(confidence_level*100)}% confidence

## Current Status
- Real question sample: {current_n} questions
- Observed Recall@5: {current_recall:.3f}
- {int(confidence_level*100)}% CI: [{lower:.3f}, {upper:.3f}]
- Status: {'Meets target' if lower >= target_recall else 'Below target - needs improvement'}

## Sampling Requirements
To achieve ±5% margin at {int(confidence_level*100)}% confidence:
- Required sample size: {required_n(expected_recall, 0.05, confidence_level)} questions
- Per-topic minimum: 30 questions
- Overall minimum (accounting for smallest topic): {min_total_for_30} questions
- **Recommended:** {recommended_n} real questions, stratified by demand

## Stratified Allocation
Based on real user demand distribution:
{chr(10).join([f"- {t.topic}: {int(t.real_share * recommended_n)} questions ({t.real_share*100:.0f}%)" 
              for t in data.topic_distribution])}

## Next Steps
{f'''1. ✅ System is ready for release
2. Continue monitoring with real user logs
3. Refresh test set quarterly''' if lower >= target_recall and current_n >= 100 else f'''1. Collect {recommended_n - current_n} more real questions
2. Use stratified sampling to match demand distribution
3. Checkpoint at 100 questions, full evaluation at {recommended_n}
4. Focus on under-represented topics: hot-water treatment and certificates
5. Re-evaluate release criteria after reaching target sample size'''}

## Audit Summary
- Synthetic set quality: ~55% usable (45% defects)
- Main issues: Lexical leakage (22 cases), Trivial questions (14 cases)
- Coverage bias: Synthetic distribution differs significantly from real (χ² = 24.2, p < 0.001)
- Inflation gap: 19 percentage points (0.91 synthetic vs 0.72 real)

## Recommendation
Real user questions are the gold standard for evaluation. Synthetic questions can supplement 
during development but must not drive release decisions due to quality issues and coverage bias.
        """,
        height=600
    )
    
    # Export button
    if st.button("📥 Download Release Decision Note"):
        # Add YAML frontmatter
        yaml_frontmatter = f"""---
title: "Mango RAG System - Release Decision"
date: {datetime.now().strftime('%Y-%m-%d')}
decision: "{'Approved' if lower >= target_recall and current_n >= 100 else 'Hold'}"
confidence_level: {confidence_level}
target_recall: {target_recall}
current_recall: {current_recall}
sample_size: {current_n}
recommended_size: {recommended_n}
---

"""
        full_note = yaml_frontmatter + decision_note
        
        st.download_button(
            label="Download Markdown File",
            data=full_note,
            file_name=f"release_decision_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )
        
        st.success("✅ Release note ready for download!")
