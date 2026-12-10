"""
Page 3: Inflation Analysis - Why the synthetic score is inflated.
"""

import streamlit as st
import pandas as pd
from app.data import AuditData
from app.utils import wilson_interval, overlap_metrics
from app.charts import create_waterfall_chart, create_error_bar_chart, apply_common_theme

# Hardcoded leakage demo data
DEMO_CHUNKS = {
    "Chunk 1 - Hot Water Treatment": """
    Hot water treatment is mandatory for mango exports to many countries. The fruit must be 
    immersed in water at 46.5°C for 60-90 minutes to kill fruit fly larvae. The treatment 
    temperature and duration are critical - too low and pests survive, too high and fruit quality degrades.
    """,
    
    "Chunk 2 - Pesticide Residue Limits": """
    Maximum Residue Limits (MRLs) vary by importing country. The European Union enforces strict limits, 
    with a default MRL of 0.01 mg/kg for non-approved pesticides. Japan and the US have specific MRLs 
    for each approved substance. Growers must maintain detailed spray records and observe pre-harvest intervals.
    """,
    
    "Chunk 3 - Packhouse Registration": """
    Export packhouses must register with APEDA and meet hygiene standards. The facility requires separate 
    areas for receiving, washing, sorting, and packing. Cold storage at 12-14°C is mandatory. Regular 
    third-party audits verify compliance with food safety protocols.
    """,
    
    "Chunk 4 - Phytosanitary Certificate": """
    A phytosanitary certificate is an official document attesting that plants or plant products have been 
    inspected and are free from quarantine pests. The certificate is issued by the Plant Quarantine Division 
    and must accompany each export shipment. It includes lot identification and treatment details.
    """,
    
    "Chunk 5 - General Background": """
    India is the world's largest mango producer, with Ratnagiri Alphonso mangoes commanding premium prices. 
    The export season runs from April to July. Major export destinations include UAE, UK, USA, and Japan. 
    Export procedures involve hot water treatment, quality inspection, and phytosanitary certification.
    """
}

DEMO_QUESTIONS = {
    "Leaky (Chunk 1)": "Why must the fruit be immersed in water at 46.5°C for 60-90 minutes to kill fruit fly larvae?",
    "Leaky (Chunk 2)": "What is the default MRL of 0.01 mg/kg for non-approved pesticides in the European Union?",
    "Trivial (Chunk 3)": "What temperature range is mandatory for cold storage?",
    "Realistic (Chunk 1)": "Ambyasathi pani kiti degree var garam karayche?",  # Marathi-English mix
    "Realistic (Chunk 4)": "Phytosanitary certificate kase milnar? Kay process aahe?",
    "Multi-step (Chunk 1)": "If my facility doesn't have hot water treatment, can I still export? What are the alternatives?"
}

def render(data: AuditData, config: dict):
    """Render the Inflation Analysis page."""
    
    st.title("📉 Inflation Analysis: Why Scores Are Misleading")
    
    st.markdown("""
    The synthetic recall@5 of 0.91 drops to 0.72 on real questions. Let's understand 
    why through a waterfall analysis, confidence intervals, and a leakage demonstration.
    """)
    
    # Get recall metrics
    all_synthetic = next((m for m in data.recall_metrics if 'all' in m.test_set.lower()), None)
    good_synthetic = next((m for m in data.recall_metrics if 'good' in m.test_set.lower()), None)
    real_questions = next((m for m in data.recall_metrics if 'real' in m.test_set.lower()), None)
    
    # Waterfall chart
    st.subheader("Recall@5 Degradation Path")
    
    if all_synthetic and good_synthetic and real_questions:
        defect_drop = good_synthetic.recall_at_5 - all_synthetic.recall_at_5
        real_shift = real_questions.recall_at_5 - good_synthetic.recall_at_5
        
        stages = [
            "All Synthetic",
            "Remove Defects",
            "Good Synthetic",
            "Real User Shift",
            "Real Questions"
        ]
        
        values = [
            all_synthetic.recall_at_5,
            defect_drop,
            good_synthetic.recall_at_5,
            real_shift,
            real_questions.recall_at_5
        ]
        
        fig = create_waterfall_chart(stages, values, title="How Recall@5 Degrades from Synthetic to Real")
        fig.update_layout(height=450)
        fig = apply_common_theme(fig)
        st.plotly_chart(fig, use_container_width=True)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                "Defect Inflation",
                f"{abs(defect_drop):.3f}",
                delta=f"{abs(defect_drop)*100:.1f} pp",
                delta_color="inverse",
                help="Performance drop when removing leaky, trivial, and bad questions"
            )
        
        with col2:
            st.metric(
                "Real User Gap",
                f"{abs(real_shift):.3f}",
                delta=f"{abs(real_shift)*100:.1f} pp",
                delta_color="inverse",
                help="Remaining gap between clean synthetic and real questions"
            )
    
    # Error bar chart with confidence intervals
    st.subheader("Confidence Intervals Comparison")
    
    test_sets = []
    recalls = []
    lower_bounds = []
    upper_bounds = []
    sample_sizes = []
    
    for metric in [all_synthetic, good_synthetic, real_questions]:
        if metric:
            test_sets.append(metric.test_set)
            recalls.append(metric.recall_at_5)
            sample_sizes.append(metric.sample_size)
            
            lower, upper = wilson_interval(
                metric.recall_at_5, 
                metric.sample_size, 
                config['confidence_level']
            )
            lower_bounds.append(lower)
            upper_bounds.append(upper)
    
    if test_sets:
        fig = create_error_bar_chart(
            test_sets, recalls, lower_bounds, upper_bounds, sample_sizes,
            title=f"{int(config['confidence_level']*100)}% Confidence Intervals (Wilson Score)"
        )
        fig.update_layout(height=450)
        fig = apply_common_theme(fig)
        st.plotly_chart(fig, use_container_width=True)
        
        st.info("""
        **Observation:** The wide confidence interval for real questions (n=40) overlaps with 
        the good synthetic interval. Part of the gap may be sampling noise, but systematic 
        differences in question characteristics also contribute.
        """)
    
    # Leakage demonstration panel
    st.markdown("---")
    st.subheader("Leakage Demonstration")
    
    st.markdown("""
    **Lexical leakage** occurs when synthetic questions copy exact wording from chunks, 
    making them artificially easy to retrieve. Let's analyze word overlap patterns.
    """)
    
    col1, col2 = st.columns([2, 3])
    
    with col1:
        selected_chunk = st.selectbox(
            "Select a chunk:",
            list(DEMO_CHUNKS.keys())
        )
        
        st.text_area(
            "Chunk content:",
            DEMO_CHUNKS[selected_chunk],
            height=200,
            disabled=True
        )
    
    with col2:
        selected_question = st.selectbox(
            "Select a question:",
            list(DEMO_QUESTIONS.keys())
        )
        
        question_text = DEMO_QUESTIONS[selected_question]
        st.text_input("Question:", question_text, disabled=True)
        
        # Calculate overlap metrics
        metrics = overlap_metrics(question_text, DEMO_CHUNKS[selected_chunk])
        
        st.markdown("#### Overlap Analysis")
        
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        
        with metric_col1:
            overlap_pct = metrics['word_overlap'] * 100
            color = "🔴" if overlap_pct > 70 else "🟡" if overlap_pct > 40 else "🟢"
            st.metric(
                "Word Overlap",
                f"{overlap_pct:.1f}%",
                help="Jaccard similarity: fraction of question words in chunk"
            )
            st.markdown(f"{color} {'HIGH LEAKAGE' if overlap_pct > 70 else 'Medium' if overlap_pct > 40 else 'Low'}")
        
        with metric_col2:
            st.metric(
                "Longest Run",
                f"{metrics['longest_run']} words",
                help="Longest consecutive word sequence shared"
            )
            if metrics['longest_run'] > 5:
                st.markdown("🔴 VERBATIM COPYING")
            elif metrics['longest_run'] > 3:
                st.markdown("🟡 Significant overlap")
            else:
                st.markdown("🟢 Acceptable")
        
        with metric_col3:
            st.metric(
                "TF-IDF Rank",
                metrics['tfidf_rank'],
                help="Simulated rank (1=best, 10=worst)"
            )
            if metrics['tfidf_rank'] <= 2:
                st.markdown("🔴 Artificially high rank")
            else:
                st.markdown("🟢 Realistic rank")
        
        # Explanation
        if "Leaky" in selected_question:
            st.warning("""
            **Leaky question detected:** High word overlap with exact phrases from the chunk. 
            This makes retrieval artificially easy and inflates recall scores.
            """)
        elif "Trivial" in selected_question:
            st.warning("""
            **Trivial question detected:** Answer is a single value in the first sentence. 
            Any keyword match retrieves the right chunk.
            """)
        else:
            st.success("""
            **Realistic question:** Uses natural grower phrasing (Marathi-English mix), 
            lower lexical overlap, more challenging retrieval.
            """)
    
    # Explanation panels
    st.markdown("---")
    st.subheader("Why the Score Is Inflated")
    
    with st.expander("💡 (a) How Leakage and Trivial Questions Inflate Retrieval"):
        st.markdown("""
        **Lexical Leakage:**
        - Synthetic questions copy exact phrases from chunks (e.g., "fruit must be immersed in water at 46.5°C")
        - TF-IDF and BM25 retrievers heavily weight exact word matches
        - Result: Gold chunk always ranks #1, artificially high recall
        
        **Trivial Questions:**
        - Answer is a single word/number in the chunk's first sentence
        - Any keyword match (e.g., "temperature", "MRL") retrieves the chunk
        - Result: No discriminative power, inflated scores
        
        **Impact:** These 45% of questions inflate recall by ~11 points (0.91 → 0.80)
        """)
    
    with st.expander("💡 (b) Why Good Synthetic Still Differs from Real (0.80 vs 0.72)"):
        st.markdown("""
        Even after removing defects, clean synthetic questions score 8 points higher than real. Why?
        
        1. **Topic Mix Mismatch:** Synthetic follows corpus distribution, real follows user demand
           - Under-represents hot-water (14% vs 30%) and certificates (9% vs 25%)
           - Over-represents residue limits (38% vs 25%)
        
        2. **Language Gap:** Real growers use Marathi-English mix, synthetic is formal English
           - "Ambyasathi pani kiti degree var garam karayche?" vs "What is the hot water treatment temperature?"
           - Lower lexical overlap with English chunks
        
        3. **Multi-Step Questions:** Real users ask complex questions spanning multiple topics
           - "If I don't have hot water facility, can I still export?"
           - Synthetic questions are single-step, chunk-focused
        
        4. **Generation Bias:** Questions written with chunk in view
           - Even without copying, synthetic questions "know" what's in the chunk
           - Real users don't have this advantage
        
        5. **Small Sample Noise:** n=40 is small, 95% CI is wide [0.56, 0.84]
           - Some of the gap may be sampling variability
        
        **Conclusion:** Need real questions for valid evaluation, synthetic is development-only.
        """)
