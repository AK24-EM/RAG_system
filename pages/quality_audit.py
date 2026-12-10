"""
Page 2: Quality Audit - Analyze findings and estimate usable questions.
"""

import streamlit as st
import pandas as pd
from app.data import AuditData, AuditFindings
from app.utils import wilson_interval
from app.charts import create_donut_chart, create_stacked_bar, apply_common_theme

def _finding_color(label: str) -> str:
    """Return a consistent hex color for an audit finding category."""
    lower = label.lower()
    if 'good' in lower:
        return '#28a745'
    if 'leak' in lower or 'trivial' in lower:
        return '#ffc107'
    if 'unanswerable' in lower or 'ambiguous' in lower or 'wrong' in lower:
        return '#dc3545'
    return '#6c757d'


def _get_finding_count(df: pd.DataFrame, *keywords: str) -> int:
    """Return summed Count for rows whose Finding matches any keyword."""
    mask = df['Finding'].astype(str).str.lower().apply(
        lambda s: any(kw in s for kw in keywords)
    )
    return int(df.loc[mask, 'Count'].sum())


def render(data: AuditData, config: dict):
    """Render the Quality Audit page."""
    
    st.title("🔍 Quality Audit Statistics")
    
    st.markdown("""
    Expert audit of a sample reveals quality issues in the synthetic question set.
    Let's quantify the problems and estimate how many questions are actually usable.
    """)
    
    # Editable findings table
    st.subheader("Audit Findings")
    
    # Convert findings to DataFrame for editing
    findings_df = pd.DataFrame([
        {
            'Finding': f.finding,
            'Count': f.count,
            'Share': f"{(f.count / config['audit_sample_size']) * 100:.1f}%"
        }
        for f in data.audit_findings
    ])
    
    # Display as editable table
    edited_df = st.data_editor(
        findings_df,
        disabled=['Finding', 'Share'],
        num_rows="fixed",
        use_container_width=True
    )
    
    # Validate sum
    total_count = edited_df['Count'].sum()
    expected_total = config['audit_sample_size']
    
    if total_count != expected_total:
        st.error(f"⚠️ Counts must sum to {expected_total}. Current sum: {total_count}")
    else:
        st.success(f"✅ Counts sum to {expected_total}")
    
    # Calculate shares
    st.subheader("Quality Breakdown")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Donut chart
        labels = edited_df['Finding'].tolist()
        values = edited_df['Count'].tolist()
        
        # Map colors: Good = green, Leaky/Trivial = amber, Unanswerable/Wrong = red
        colors = [_finding_color(label) for label in labels]
        
        fig = create_donut_chart(
            labels=labels,
            values=values,
            colors=colors,
            title="Audit Findings Distribution"
        )
        fig = apply_common_theme(fig)
        st.plotly_chart(fig, use_container_width=True)
    
    good_count = _get_finding_count(edited_df, 'good')
    good_share = good_count / total_count if total_count > 0 else 0.0

    with col2:
        # Shares table
        shares_df = pd.DataFrame({
            'Finding': edited_df['Finding'],
            'Count': edited_df['Count'],
            'Share': edited_df['Count'] / total_count if total_count > 0 else 0.0
        })
        shares_df['Share'] = shares_df['Share'].apply(lambda x: f"{x*100:.1f}%")
        
        st.dataframe(shares_df, use_container_width=True, hide_index=True)
        
        # Key metrics
        st.metric(
            "Usable Question Share",
            f"{good_share*100:.1f}%",
            help="Percentage of questions that are good quality"
        )
    
    # Usable estimate with confidence interval
    st.markdown("---")
    st.subheader("Usable Question Estimate")
    
    sample_size = config['audit_sample_size']
    synthetic_total = config['synthetic_total']
    
    # Point estimate
    usable_estimate = int((good_count / sample_size) * synthetic_total)
    
    # Wilson confidence interval
    p = good_count / sample_size
    lower, upper = wilson_interval(p, sample_size, config['confidence_level'])
    lower_estimate = int(lower * synthetic_total)
    upper_estimate = int(upper * synthetic_total)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Point Estimate", usable_estimate)
    
    with col2:
        st.metric(
            f"{int(config['confidence_level']*100)}% CI Lower",
            lower_estimate
        )
    
    with col3:
        st.metric(
            f"{int(config['confidence_level']*100)}% CI Upper",
            upper_estimate
        )
    
    st.info(f"""
    **Formula:** `{good_count} / {sample_size} × {synthetic_total} = {usable_estimate}`

    **Interpretation:** Based on the audit sample, we estimate approximately **{usable_estimate}** 
    of the {synthetic_total} synthetic questions are usable. With {int(config['confidence_level']*100)}% confidence, 
    the true number is between {lower_estimate} and {upper_estimate}.
    """)
    
    # Stacked bar showing usable vs unusable
    st.subheader("Usable vs Unusable Questions")
    
    unusable_estimate = synthetic_total - usable_estimate
    
    fig = create_stacked_bar(
        categories=['Synthetic Question Set'],
        values_dict={
            'Usable': [usable_estimate],
            'Unusable': [unusable_estimate]
        },
        colors_dict={
            'Usable': '#28a745',
            'Unusable': '#dc3545'
        },
        title=f"Projected Split of {synthetic_total} Synthetic Questions",
        horizontal=True
    )
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    # Scaled defects table
    st.subheader("Defects Scaled to Full Set")
    
    defect_df = edited_df[~edited_df['Finding'].astype(str).str.lower().str.contains('good', na=False)].copy()
    scaled_col = f'Scaled to {synthetic_total}'
    defect_df[scaled_col] = defect_df['Count'].apply(
        lambda x: int((x / sample_size) * synthetic_total)
    )
    
    st.dataframe(defect_df[['Finding', 'Count', scaled_col]], 
                 use_container_width=True, hide_index=True)
    
    # Takeaway
    unusable_pct = (1 - good_share) * 100
    leaky_count = _get_finding_count(edited_df, 'leak')
    trivial_count = _get_finding_count(edited_df, 'trivial')
    st.warning(f"""
    **📌 Key Takeaway:** About **{unusable_pct:.0f}%** of the synthetic set is unusable as generated.
    The main issues are lexical leakage ({leaky_count} cases) 
    and trivial questions ({trivial_count} cases).
    """)
    
    # Export
    if st.button("📥 Export Audit Data CSV"):
        csv = edited_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name="audit_findings.csv",
            mime="text/csv"
        )
