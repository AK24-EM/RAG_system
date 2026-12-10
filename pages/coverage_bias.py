"""
Page 4: Coverage Bias - Topic distribution analysis and stratified sampling.
"""

import streamlit as st
import pandas as pd
from app.data import AuditData
from app.utils import chi_square_vs_expected, allocate
from app.charts import (create_grouped_bar_chart, create_diverging_bar_chart, 
                        apply_common_theme)

def render(data: AuditData, config: dict):
    """Render the Coverage Bias page."""
    
    st.title("📈 Coverage Bias Analysis")
    
    st.markdown("""
    Synthetic questions generated from chunks inherit the **corpus distribution**, not the 
    **user demand distribution**. This creates coverage bias that misrepresents actual usage.
    """)
    
    # Coverage comparison table
    st.subheader("Topic Distribution Comparison")
    
    # Build comparison table
    comparison_data = []
    for topic_dist in data.topic_distribution:
        diff_synth_real = (topic_dist.synthetic_share - topic_dist.real_share) * 100
        
        comparison_data.append({
            'Topic': topic_dist.topic,
            'Corpus %': f"{topic_dist.corpus_share*100:.0f}%",
            'Synthetic %': f"{topic_dist.synthetic_share*100:.0f}%",
            'Real %': f"{topic_dist.real_share*100:.0f}%",
            'Difference': f"{diff_synth_real:+.0f}pp",
            'Status': '🔴 Under-represented' if diff_synth_real < -5 else 
                     '🟢 Over-represented' if diff_synth_real > 5 else '⚪ Balanced'
        })
    
    comparison_df = pd.DataFrame(comparison_data)

    def _style_coverage_cell(val: str) -> str:
        s = str(val)
        if '🔴' in s or (s.endswith('pp') and s.startswith('-') and float(s[:-2]) < -5):
            return 'background-color: #f8d7da; color: #721c24;'
        if '🟢' in s or (s.endswith('pp') and s.startswith('+') and float(s[:-2]) > 5):
            return 'background-color: #d4edda; color: #155724;'
        if '⚪' in s:
            return 'background-color: #f8f9fa; color: #383d41;'
        return ''

    styled_comparison = comparison_df.style.map(
        _style_coverage_cell, subset=['Difference', 'Status']
    )
    st.dataframe(styled_comparison, use_container_width=True, hide_index=True)
    
    # Key findings
    under_rep = [row for row in comparison_data if '🔴' in row['Status']]
    over_rep = [row for row in comparison_data if '🟢' in row['Status']]
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Under-represented Topics", len(under_rep))
        for topic in under_rep:
            st.markdown(f"- **{topic['Topic']}**: {topic['Difference']}")
    
    with col2:
        st.metric("Over-represented Topics", len(over_rep))
        for topic in over_rep:
            st.markdown(f"- **{topic['Topic']}**: {topic['Difference']}")
    
    # Grouped bar chart
    st.subheader("Distribution Comparison")
    
    topics = [t.topic for t in data.topic_distribution]
    distributions = {
        'Corpus': [t.corpus_share for t in data.topic_distribution],
        'Synthetic': [t.synthetic_share for t in data.topic_distribution],
        'Real': [t.real_share for t in data.topic_distribution]
    }
    
    fig = create_grouped_bar_chart(
        topics, distributions,
        title="Topic Coverage: Corpus vs Synthetic vs Real"
    )
    fig.update_layout(height=450)
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    # Diverging bar chart
    st.subheader("Coverage Gaps (Synthetic - Real)")
    
    differences = [(t.synthetic_share - t.real_share) * 100 for t in data.topic_distribution]
    
    fig = create_diverging_bar_chart(
        topics, differences,
        title="Topic Representation: Synthetic vs Real (percentage points)"
    )
    fig.update_layout(height=400)
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    st.info("""
    **Key Insight:** Synthetic shares stay within ±3 points of corpus shares, while real 
    shares differ by up to 16 points. **Generation from chunks copies the corpus, not demand.**
    """)
    
    # Chi-square test
    st.markdown("---")
    st.subheader("Statistical Significance Test")
    
    # Calculate real question counts (from share of real_question_count)
    real_total = config.get('real_question_count', 40)
    real_counts = [int(t.real_share * real_total) for t in data.topic_distribution]
    synthetic_shares = [t.synthetic_share for t in data.topic_distribution]
    
    try:
        chi2, p_value, df = chi_square_vs_expected(real_counts, synthetic_shares)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Chi-square (χ²)", f"{chi2:.2f}")
        with col2:
            st.metric("p-value", f"{p_value:.4f}")
        with col3:
            st.metric("Degrees of Freedom", df)
        
        if p_value < 0.001:
            st.error(f"""
            **Highly significant difference** (p < 0.001): The real question distribution 
            differs significantly from the synthetic distribution. We reject the null hypothesis 
            that they come from the same distribution.
            """)
        elif p_value < 0.05:
            st.warning(f"""
            **Significant difference** (p = {p_value:.3f}): There is evidence that real and 
            synthetic distributions differ.
            """)
        else:
            st.success(f"""
            **No significant difference** (p = {p_value:.3f}): Cannot reject the hypothesis 
            that distributions match.
            """)
        
        st.markdown(f"""
        **Chi-square test details:**
        - Observed: {real_counts} (real question counts per topic)
        - Expected shares: {[f"{s:.2f}" for s in synthetic_shares]} (synthetic distribution)
        - χ² = {chi2:.2f}, df = {df}, p = {p_value:.4f}
        """)
        
    except Exception as e:
        st.error(f"Chi-square test failed: {str(e)}")
    
    # Explanation
    with st.expander("💡 Why Are Hot-Water and Certificate Under-represented?"):
        st.markdown("""
        **Short procedural sections → Fewer chunks → Fewer synthetic questions**
        
        1. **Hot-water treatment (15% corpus, 30% real demand):**
           - Short procedural section (5-6 paragraphs)
           - Produces only 15% of corpus chunks
           - But growers ask about it constantly (most critical requirement)
           - Under-represented by 16 points in synthetic set
        
        2. **Phytosanitary certificates (10% corpus, 25% real demand):**
           - Brief administrative section
           - Produces only 10% of corpus chunks
           - But required for every shipment, frequently asked about
           - Under-represented by 16 points
        
        3. **Residue limits (35% corpus, 25% real demand):**
           - Extensive tables and country-specific details
           - Produces 35% of corpus chunks
           - Less frequently asked (growers follow standard practices)
           - Over-represented by 13 points
        
        **Lesson:** Generation from chunks amplifies corpus bias. Use real user logs to set targets.
        """)
    
    # Stratified sampling plan
    st.markdown("---")
    st.subheader("Stratified Sampling Plan")
    
    st.markdown("""
    To build a test set that matches real usage, allocate questions using the **real distribution** 
    instead of the corpus/synthetic distribution.
    """)
    
    target_size = st.slider(
        "Target test set size:",
        min_value=100,
        max_value=1000,
        value=config['test_set_size'],
        step=50
    )
    
    # Allocate using real shares
    real_shares = [t.real_share for t in data.topic_distribution]
    allocations = allocate(target_size, real_shares)
    
    # Build allocation table
    allocation_df = pd.DataFrame({
        'Topic': topics,
        'Real Share': [f"{s*100:.0f}%" for s in real_shares],
        'Target Count': allocations,
        'Status': ['⚠️ Below minimum' if a < 30 else '✅ Adequate' for a in allocations]
    })
    
    st.dataframe(allocation_df, use_container_width=True, hide_index=True)
    
    # Warnings
    if any(a < 30 for a in allocations):
        st.warning("""
        ⚠️ Some topics have fewer than 30 questions, which may lack statistical power for 
        per-topic evaluation. Consider increasing the total test set size or combining topics.
        """)
    
    if sum(allocations) != target_size:
        st.error(f"⚠️ Allocation error: sum = {sum(allocations)}, expected {target_size}")
    else:
        st.success(f"✅ Allocations sum to {target_size} exactly (largest-remainder method)")
    
    # Visualization
    fig = create_grouped_bar_chart(
        topics,
        {'Target Count': allocations},
        title=f"Stratified Allocation for {target_size} Questions"
    )
    fig.update_layout(height=400)
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    # Export CSV
    if st.button("📥 Export Stratified Plan CSV"):
        export_df = pd.DataFrame({
            'Topic': topics,
            'Corpus %': [t.corpus_share for t in data.topic_distribution],
            'Synthetic %': [t.synthetic_share for t in data.topic_distribution],
            'Real %': [t.real_share for t in data.topic_distribution],
            'Target Count': allocations,
            'Notes': ['Under-represented' if (data.topic_distribution[i].synthetic_share - 
                      data.topic_distribution[i].real_share) < -0.05 else 
                      'Over-represented' if (data.topic_distribution[i].synthetic_share - 
                      data.topic_distribution[i].real_share) > 0.05 else 'Balanced' 
                      for i in range(len(topics))]
        })
        
        csv = export_df.to_csv(index=False)
        st.download_button(
            label="Download Stratified Plan CSV",
            data=csv,
            file_name=f"stratified_plan_{target_size}.csv",
            mime="text/csv"
        )
