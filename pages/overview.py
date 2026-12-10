"""
Page 1: Overview - Shows the inflation problem and task checklist.
"""

import streamlit as st
from datetime import datetime
from app.data import AuditData

def render(data: AuditData, config: dict):
    """Render the Overview page."""
    
    st.title("📊 Overview: The Synthetic Test Set Problem")
    
    # Problem summary
    st.markdown("""
    The Ratnagiri Mango Growers' Export Board's RAG assistant needs reliable evaluation.
    The team generated 600 synthetic questions from indexed chunks, but before trusting
    these for release decisions, we must audit them for quality and bias.
    """)
    
    # Key metrics
    st.subheader("Key Performance Metrics")
    
    # Find the three recall metrics
    all_synthetic = next((m for m in data.recall_metrics if 'all' in m.test_set.lower() or 'synthetic' in m.test_set.lower()), None)
    good_synthetic = next((m for m in data.recall_metrics if 'good' in m.test_set.lower()), None)
    real_questions = next((m for m in data.recall_metrics if 'real' in m.test_set.lower()), None)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if all_synthetic:
            st.metric(
                "All Synthetic Questions",
                f"{all_synthetic.recall_at_5:.2f}",
                help=f"Recall@5 on all {all_synthetic.sample_size} synthetic questions"
            )
    
    with col2:
        if good_synthetic:
            st.metric(
                "Good Synthetic Only",
                f"{good_synthetic.recall_at_5:.2f}",
                help=f"Recall@5 on {good_synthetic.sample_size} quality-filtered questions"
            )
    
    with col3:
        if real_questions:
            st.metric(
                "Real User Questions",
                f"{real_questions.recall_at_5:.2f}",
                help=f"Recall@5 on {real_questions.sample_size} actual user questions"
            )
    
    with col4:
        if all_synthetic and real_questions:
            inflation = all_synthetic.recall_at_5 - real_questions.recall_at_5
            st.metric(
                "Inflation Gap",
                f"{inflation:.2f}",
                delta=f"{inflation*100:.0f} percentage points",
                delta_color="inverse",
                help="Difference between synthetic and real recall scores"
            )
    
    # Warning banner
    st.markdown("""
    <div class="warning-banner">
        ⚠️ DO NOT RELEASE ON THE 0.91 SCORE
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    The synthetic test set shows artificially inflated performance. This dashboard walks
    through the audit process to understand why and design a better evaluation strategy.
    """)
    
    # Tasks overview
    st.subheader("Audit Tasks")
    
    tasks_data = {
        "Task": [
            "105.1 Quality of synthetic set",
            "105.2 Why synthetic score is inflated",
            "105.3 Coverage bias",
            "105.4 Better generation pipeline",
            "105.5 Release decision"
        ],
        "Deliverable": [
            "Audit statistics, usable-question estimate",
            "Explanation of leakage and gap analysis",
            "Coverage comparison, stratified sampling plan",
            "Pipeline design with filtering stages",
            "Release criteria, real question requirements"
        ],
        "Page": [
            "🔍 Quality Audit",
            "📉 Inflation Analysis",
            "📈 Coverage Bias",
            "⚙️ Pipeline Design",
            "✅ Release Decision"
        ]
    }
    
    st.table(tasks_data)
    
    # Context section
    st.markdown("---")
    st.subheader("Context: Mango Export RAG System")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **Domain:** Agriculture - Fruit Exports
        
        **Coverage:**
        - Hot-water treatment protocols
        - Pesticide residue limits by country
        - Packhouse registration requirements
        - Phytosanitary certificate procedures
        """)
    
    with col2:
        st.markdown("""
        **Dataset:**
        - 600 synthetic questions (LLM-generated)
        - 40 real user questions
        - 120 questions manually audited
        - 5 topic categories tracked
        """)
    
    st.info("""
    **Why this matters:** Synthetic test sets are convenient but can mislead. This audit
    demonstrates how to detect quality issues, understand coverage bias, and build
    trustworthy evaluation pipelines for RAG systems.
    """)
    
    # PDF Export with section selection
    st.markdown("---")
    st.markdown("### 📥 Export Options")
    
    with st.expander("Configure PDF Report"):
        st.markdown("**Select sections to include:**")
        
        col1, col2 = st.columns(2)
        with col1:
            include_quality = st.checkbox("Quality Audit", value=True)
            include_coverage = st.checkbox("Coverage Bias", value=True)
        with col2:
            include_stats = st.checkbox("Statistical Analysis", value=True)
            include_recommendations = st.checkbox("Recommendations", value=True)
        
        sections = []
        if include_quality:
            sections.append("Quality Audit")
        if include_coverage:
            sections.append("Coverage Bias")
        if include_stats:
            sections.append("Statistical Analysis")
        if include_recommendations:
            sections.append("Recommendations")
        
        if st.button("📄 Generate PDF Report", type="primary"):
            if not sections:
                st.error("Please select at least one section")
            else:
                try:
                    with st.spinner("Generating PDF report..."):
                        from app.exports import generate_pdf_report
                        pdf_bytes = generate_pdf_report(data, config, sections)
                        
                        st.download_button(
                            label="⬇️ Download PDF Report",
                            data=pdf_bytes,
                            file_name=f"mango_rag_audit_{datetime.now().strftime('%Y%m%d')}.pdf",
                            mime="application/pdf"
                        )
                        st.success("✅ PDF generated successfully!")
                except Exception as e:
                    st.error(f"❌ Error generating PDF: {str(e)}")
                    st.info("Note: PDF generation requires kaleido package. Install with: pip install kaleido")
