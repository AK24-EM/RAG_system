"""Simple test to verify pages work"""
import streamlit as st
from app.data import get_default_data

st.set_page_config(page_title="Mango RAG Auditor", page_icon="🥭", layout="wide")

# Initialize session state
if 'data' not in st.session_state:
    try:
        st.session_state.data = get_default_data()
        st.session_state.config = {
            'synthetic_total': 600,
            'audit_sample_size': 120,
            'test_set_size': 300,
            'confidence_level': 0.95,
            'real_question_count': 40
        }
        st.success("✅ Data loaded successfully!")
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.stop()

# Sidebar
with st.sidebar:
    st.title("🥭 Mango RAG Auditor")
    page = st.radio("Navigate to:", [
        "Overview",
        "Quality Audit", 
        "Inflation Analysis",
        "Coverage Bias",
        "Pipeline Design",
        "Release Decision"
    ])

# Route to pages
try:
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
except Exception as e:
    st.error(f"❌ Error rendering page: {e}")
    st.exception(e)
