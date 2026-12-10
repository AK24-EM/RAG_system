"""
Page 5: Pipeline Design - Better generation pipeline with filtering.
"""

import streamlit as st
import pandas as pd
import graphviz
from app.data import AuditData
from app.charts import create_funnel_chart, apply_common_theme

def render(data: AuditData, config: dict):
    """Render the Pipeline Design page."""
    
    st.title("⚙️ Generation Pipeline Design")
    
    st.markdown("""
    Based on the audit findings, here's a 7-stage pipeline for generating trustworthy 
    synthetic test sets with quality filtering and expert review.
    """)
    
    # Pipeline flowchart
    st.subheader("Pipeline Stages")
    
    diagram = graphviz.Digraph()
    diagram.attr(rankdir='LR', size='10,5')
    
    # Nodes
    diagram.node('1', '1. Quotas', shape='box', style='filled', fillcolor='lightblue')
    diagram.node('2', '2. Seeds', shape='box', style='filled', fillcolor='lightgreen')
    diagram.node('3', '3. Generate', shape='box', style='filled', fillcolor='lightyellow')
    diagram.node('4', '4. Filter', shape='box', style='filled', fillcolor='lightcoral')
    diagram.node('5', '5. Review', shape='box', style='filled', fillcolor='lightpink')
    diagram.node('6', '6. Freeze', shape='box', style='filled', fillcolor='lightgray')
    diagram.node('7', '7. Refresh', shape='box', style='filled', fillcolor='lavender')
    
    # Edges
    diagram.edge('1', '2')
    diagram.edge('2', '3')
    diagram.edge('3', '4')
    diagram.edge('4', '5')
    diagram.edge('5', '6')
    diagram.edge('6', '7')
    diagram.edge('7', '1', style='dashed', label='quarterly')
    
    st.graphviz_chart(diagram)
    
    # Stage details
    with st.expander("📋 Stage 1: Quotas - Set Per-Topic Targets"):
        st.markdown("""
        **Goal:** Allocate questions to match **real user distribution**, not corpus distribution.
        
        **Process:**
        1. Analyze real user logs to determine demand distribution
        2. Set per-topic quotas using stratified sampling (e.g., 90, 75, 30, 75, 30 for 300 total)
        3. Ensure minimum of 30 questions per topic for statistical power
        
        **Input:** Real question logs, target test set size  
        **Output:** Per-topic quotas (e.g., Hot-water: 90, Residue: 75, ...)
        """)
    
    with st.expander("📋 Stage 2: Seeds - Sample Diverse Chunks"):
        st.markdown("""
        **Goal:** Select diverse, representative chunks per topic as generation seeds.
        
        **Process:**
        1. Sample chunks from each topic (over-sample by 2-3x for redundancy)
        2. Include chunks with Marathi phrases and colloquial language
        3. Prioritize procedural sections over reference tables
        4. Add few-shot examples of realistic grower questions
        
        **Input:** Corpus chunks, topic labels  
        **Output:** Seed chunks per topic (e.g., 30 chunks × 5 topics)
        """)
    
    with st.expander("📋 Stage 3: Generate - Create Questions with LLM"):
        st.markdown("""
        **Goal:** Generate candidate questions from seed chunks using LLM.
        
        **Generation Prompt Template:**
        ```
        You are helping create test questions for a mango export RAG system.
        
        Context chunk:
        {chunk_text}
        
        Generate 3 diverse questions that a mango grower might ask about this topic:
        1. Use natural language mixing Marathi and English (e.g., "treatment sathi pani kiti degree var garam karayche?")
        2. Include multi-step questions that require reasoning across information
        3. Avoid copying exact phrases from the chunk
        4. Write questions from a grower's perspective, not formal documentation
        5. Vary difficulty: some simple factual, some complex procedural
        
        Output format:
        Q1: [question]
        Q2: [question]
        Q3: [question]
        ```
        
        **Input:** Seed chunks, generation prompt  
        **Output:** Raw questions (e.g., 3 per chunk × 150 chunks = 450 raw questions)
        """)
        
        st.code("""
# Example generation code
def generate_questions(chunk, model="gpt-4"):
    prompt = GENERATION_TEMPLATE.format(chunk_text=chunk)
    response = llm.complete(prompt)
    questions = parse_questions(response)
    return questions
        """, language="python")
    
    with st.expander("📋 Stage 4: Filter - Apply Quality Checks"):
        st.markdown("""
        **Goal:** Remove leaky, trivial, and unanswerable questions automatically.
        
        **Filters:**
        1. **Word overlap filter:** Reject if >70% Jaccard similarity with chunk
        2. **Triviality check:** Reject if answer is single word in first sentence
        3. **Answerability check:** Use LLM to verify question can be answered from chunk
        4. **Deduplication:** Remove near-duplicate questions (cosine similarity >0.9)
        
        **Pass rates (typical):**
        - Overlap filter: 75% pass
        - Triviality check: 90% pass
        - Answerability check: 80% pass
        - Deduplication: 95% pass
        - **Combined: ~51% pass** (need 2x raw volume)
        
        **Input:** Raw questions  
        **Output:** Filtered questions (e.g., 450 → 230)
        """)
    
    with st.expander("📋 Stage 5: Review - Expert Sample Audit"):
        st.markdown("""
        **Goal:** Human experts validate a sample and fix remaining issues.
        
        **Process:**
        1. Randomly sample 10% of filtered questions
        2. Experts check for: quality, realism, answerability, topic accuracy
        3. Reject or fix problematic questions
        4. If defect rate >15%, iterate on generation/filtering
        5. If defect rate <10%, proceed to freeze
        
        **Input:** Filtered questions  
        **Output:** Validated questions, defect statistics
        """)
    
    with st.expander("📋 Stage 6: Freeze - Lock Test Set"):
        st.markdown("""
        **Goal:** Finalize and version-control the test set.
        
        **Process:**
        1. Randomly select questions to meet quotas exactly (e.g., 90, 75, 30, 75, 30)
        2. Document generation date, model, prompt, filters, review stats
        3. Commit to version control (Git) with provenance metadata
        4. Mark test set as frozen (no further changes)
        5. Hold out from development (use only for evaluation)
        
        **Input:** Validated questions  
        **Output:** Final test set with metadata
        """)
    
    with st.expander("📋 Stage 7: Refresh - Periodic Updates"):
        st.markdown("""
        **Goal:** Keep test set aligned with evolving user needs.
        
        **Process:**
        1. Quarterly: add 20-30 new real questions from user logs
        2. Re-analyze demand distribution, adjust quotas if needed
        3. Regenerate synthetic questions for new topics or edge cases
        4. Retire oldest synthetic questions to maintain freshness
        5. Loop back to Stage 1
        
        **Frequency:** Quarterly or when demand shifts significantly  
        **Input:** User logs, retired questions  
        **Output:** Refreshed test set
        """)
    
    # Funnel simulator
    st.markdown("---")
    st.subheader("Funnel Simulator")
    
    st.markdown("""
    Adjust filter pass rates to see how many raw questions you need to generate 
    to reach your target test set size.
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        raw_volume = st.slider("Raw questions generated:", 300, 2000, 750, 50)
        overlap_pass_rate = st.slider("Overlap filter pass rate:", 0.5, 1.0, 0.75, 0.05)
        triviality_pass_rate = st.slider("Triviality check pass rate:", 0.5, 1.0, 0.90, 0.05)
    
    with col2:
        answerability_pass_rate = st.slider("Answerability check pass rate:", 0.5, 1.0, 0.80, 0.05)
        dedup_pass_rate = st.slider("Deduplication pass rate:", 0.8, 1.0, 0.95, 0.05)
        target_size = config['test_set_size']
    
    # Calculate funnel
    after_overlap = int(raw_volume * overlap_pass_rate)
    after_triviality = int(after_overlap * triviality_pass_rate)
    after_answerability = int(after_triviality * answerability_pass_rate)
    final_count = int(after_answerability * dedup_pass_rate)
    
    combined_pass_rate = overlap_pass_rate * triviality_pass_rate * answerability_pass_rate * dedup_pass_rate
    raw_needed = int(target_size / combined_pass_rate) if combined_pass_rate > 0 else 0
    
    stages = ["Raw Generated", "After Overlap Filter", "After Triviality Check", 
              "After Answerability", "After Deduplication"]
    values = [raw_volume, after_overlap, after_triviality, after_answerability, final_count]
    
    fig = create_funnel_chart(stages, values, title="Question Filtering Funnel")
    fig.update_layout(height=500)
    fig = apply_common_theme(fig)
    st.plotly_chart(fig, use_container_width=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Final Question Count", final_count)
        if final_count < target_size:
            st.error(f"⚠️ Below target ({target_size}). Need to generate more.")
        else:
            st.success(f"✅ Above target ({target_size}). Can select best {target_size}.")
    
    with col2:
        st.metric("Raw Needed for Target", raw_needed)
        st.info(f"To get {target_size} final questions, generate ~{raw_needed} raw questions")
    
    # Sample questions table
    st.markdown("---")
    st.subheader("Sample Questions (Illustrative)")
    
    sample_data = [
        {
            'Question': 'Ambyasathi pani kiti degree var garam karayche?',
            'Language': 'Marathi-English',
            'Type': 'Single-step',
            'Overlap': 0.23,
            'Answerable': 'Yes',
            'Decision': '✅ Pass',
            'Reason': 'Natural phrasing, low overlap'
        },
        {
            'Question': 'Mango export sathi EU madhe residue limit kiti aahe?',
            'Language': 'Marathi-English',
            'Type': 'Single-step',
            'Overlap': 0.31,
            'Answerable': 'Yes',
            'Decision': '✅ Pass',
            'Reason': 'Realistic grower question'
        },
        {
            'Question': 'If packhouse not registered, can I still export? What documents needed?',
            'Language': 'English',
            'Type': 'Multi-step',
            'Overlap': 0.18,
            'Answerable': 'Yes',
            'Decision': '✅ Pass',
            'Reason': 'Multi-step, procedural reasoning'
        },
        {
            'Question': 'What temperature must mangoes undergo hot water treatment at?',
            'Language': 'English',
            'Type': 'Single-step',
            'Overlap': 0.78,
            'Answerable': 'Yes',
            'Decision': '❌ Reject',
            'Reason': 'High lexical overlap (leakage)'
        },
        {
            'Question': 'What is 46.5°C?',
            'Language': 'English',
            'Type': 'Single-step',
            'Overlap': 0.42,
            'Answerable': 'No',
            'Decision': '❌ Reject',
            'Reason': 'Trivial, unanswerable without context'
        },
        {
            'Question': 'Export sathi certificate kase milnar?',
            'Language': 'Marathi-English',
            'Type': 'Single-step',
            'Overlap': 0.19,
            'Answerable': 'Yes',
            'Decision': '✅ Pass',
            'Reason': 'Natural language, procedural'
        },
        {
            'Question': 'The phytosanitary certificate is issued by which division?',
            'Language': 'English',
            'Type': 'Single-step',
            'Overlap': 0.82,
            'Answerable': 'Yes',
            'Decision': '❌ Reject',
            'Reason': 'Copies exact phrase from chunk'
        },
        {
            'Question': 'Treatment facility nasel tar kay karayche? Dusra option aahe ka?',
            'Language': 'Marathi-English',
            'Type': 'Multi-step',
            'Overlap': 0.11,
            'Answerable': 'Partial',
            'Decision': '⚠️ Review',
            'Reason': 'Multi-step, may need expert review'
        }
    ]
    
    sample_df = pd.DataFrame(sample_data)
    st.dataframe(sample_df, use_container_width=True, hide_index=True, height=350)
    
    st.caption("**Note:** This is an illustrative set demonstrating the range of question types and filter decisions.")
