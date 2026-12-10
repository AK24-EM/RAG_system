"""
Mango RAG Test-Set Auditor - Main Application

A Streamlit dashboard for auditing synthetic test sets in RAG systems.
Based on the Ratnagiri Mango Growers' Export Board case study.
"""

import streamlit as st
from app.data import get_default_data, load_uploaded_data
import sys
import os

# Configure page
st.set_page_config(
    page_title="Mango RAG Test-Set Auditor",
    page_icon="🥭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
<style>
    .main {
        padding: 1rem;
    }
    .stMetric {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #dee2e6;
    }
    .stMetric [data-testid="stMetricValue"] {
        font-size: 2rem;
    }
    .warning-banner {
        background-color: #fff3cd;
        border: 2px solid #ffc107;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
        text-align: center;
        font-size: 1.2rem;
        font-weight: bold;
        color: #856404;
    }
    .info-banner {
        background-color: #d1ecf1;
        border: 2px solid #17a2b8;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    .success-banner {
        background-color: #d4edda;
        border: 2px solid #28a745;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'data' not in st.session_state:
    st.session_state.data = get_default_data()

if 'config' not in st.session_state:
    st.session_state.config = {
        'synthetic_total': 600,
        'audit_sample_size': 120,
        'test_set_size': 300,
        'confidence_level': 0.95,
        'real_question_count': 40
    }

if 'data_source' not in st.session_state:
    st.session_state.data_source = "hardcoded"

# Sidebar
with st.sidebar:
    st.title("🥭 Mango RAG Auditor")
    st.markdown("---")
    
    # Navigation
    st.subheader("Navigation")
    page = st.radio(
        "Go to:",
        [
            "📊 Overview",
            "🔍 Quality Audit",
            "📉 Inflation Analysis",
            "📈 Coverage Bias",
            "⚙️ Pipeline Design",
            "✅ Release Decision"
        ],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    
    # Global settings
    with st.expander("⚙️ Global Settings"):
        st.session_state.config['synthetic_total'] = st.number_input(
            "Synthetic questions total",
            min_value=100,
            max_value=2000,
            value=st.session_state.config['synthetic_total'],
            step=50
        )
        
        st.session_state.config['audit_sample_size'] = st.number_input(
            "Audit sample size",
            min_value=50,
            max_value=500,
            value=st.session_state.config['audit_sample_size'],
            step=10
        )
        
        st.session_state.config['test_set_size'] = st.number_input(
            "Target test set size",
            min_value=100,
            max_value=1000,
            value=st.session_state.config['test_set_size'],
            step=50
        )
        
        st.session_state.config['confidence_level'] = st.slider(
            "Confidence level",
            min_value=0.80,
            max_value=0.99,
            value=st.session_state.config['confidence_level'],
            step=0.01,
            format="%.2f"
        )
        
        if st.button("Reset to Defaults"):
            st.session_state.config = {
                'synthetic_total': 600,
                'audit_sample_size': 120,
                'test_set_size': 300,
                'confidence_level': 0.95,
                'real_question_count': 40
            }
            st.rerun()
    
    # Data upload
    with st.expander("📁 Data Upload"):
        st.info(f"**Current source:** {st.session_state.data_source}")
        
        audit_file = st.file_uploader("Audit findings CSV", type=['csv'])
        topic_file = st.file_uploader("Topic distribution CSV", type=['csv'])
        recall_file = st.file_uploader("Recall metrics CSV", type=['csv'])
        
        if st.button("Load Uploaded Data"):
            if audit_file and topic_file and recall_file:
                try:
                    st.session_state.data = load_uploaded_data(
                        audit_file, topic_file, recall_file
                    )
                    st.session_state.data_source = f"uploaded ({audit_file.name})"
                    st.success("✅ Data loaded successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error loading data: {str(e)}")
            else:
                st.warning("Please upload all three files")
        
        if st.button("Revert to Example Data"):
            st.session_state.data = get_default_data()
            st.session_state.data_source = "hardcoded"
            st.success("✅ Reverted to example data")
            st.rerun()

# Main content - route to appropriate page
if page == "📊 Overview":
    from pages import overview
    overview.render(st.session_state.data, st.session_state.config)
elif page == "🔍 Quality Audit":
    from pages import quality_audit
    quality_audit.render(st.session_state.data, st.session_state.config)
elif page == "📉 Inflation Analysis":
    from pages import inflation_analysis
    inflation_analysis.render(st.session_state.data, st.session_state.config)
elif page == "📈 Coverage Bias":
    from pages import coverage_bias
    coverage_bias.render(st.session_state.data, st.session_state.config)
elif page == "⚙️ Pipeline Design":
    from pages import pipeline_design
    pipeline_design.render(st.session_state.data, st.session_state.config)
elif page == "✅ Release Decision":
    from pages import release_decision
    release_decision.render(st.session_state.data, st.session_state.config)
