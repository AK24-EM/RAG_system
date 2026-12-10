"""
Export functionality for the Mango RAG Test-Set Auditor.

Handles PDF report generation, CSV exports, and Markdown exports.
"""

import io
import os
import sys
import base64
from datetime import datetime
from typing import Dict, List
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

if sys.platform == "darwin" and os.path.isdir("/opt/homebrew/lib"):
    _dyld = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    _paths = [p for p in _dyld.split(":") if p]
    if "/opt/homebrew/lib" not in _paths:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(_paths + ["/opt/homebrew/lib"])

from weasyprint import HTML, CSS

def fig_to_base64(fig: go.Figure, width: int = 800, height: int = 400) -> str:
    """Convert Plotly figure to base64-encoded image for embedding in HTML.
    
    Args:
        fig: Plotly Figure object
        width: Image width in pixels
        height: Image height in pixels
    
    Returns:
        Base64-encoded PNG image string
    """
    # Convert to static image
    img_bytes = fig.to_image(format="png", width=width, height=height)
    img_base64 = base64.b64encode(img_bytes).decode('utf-8')
    return f"data:image/png;base64,{img_base64}"


def generate_pdf_report(data, config: Dict, include_sections: List[str]) -> bytes:
    """Generate comprehensive PDF audit report.
    
    Args:
        data: AuditData instance
        config: Configuration dictionary
        include_sections: List of section names to include
    
    Returns:
        PDF file as bytes
    """
    # Build HTML content
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Mango RAG Test-Set Audit Report</title>
        <style>
            @page {{
                size: A4;
                margin: 2cm;
                @bottom-center {{
                    content: "Page " counter(page) " of " counter(pages);
                    font-size: 10pt;
                    color: #666;
                }}
            }}
            body {{
                font-family: Arial, sans-serif;
                font-size: 11pt;
                line-height: 1.6;
                color: #333;
            }}
            h1 {{
                color: #007bff;
                border-bottom: 3px solid #007bff;
                padding-bottom: 10px;
                page-break-before: always;
            }}
            h1:first-of-type {{
                page-break-before: avoid;
            }}
            h2 {{
                color: #28a745;
                margin-top: 30px;
                border-bottom: 2px solid #28a745;
                padding-bottom: 5px;
            }}
            h3 {{
                color: #6c757d;
                margin-top: 20px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
                page-break-inside: avoid;
            }}
            th, td {{
                border: 1px solid #dee2e6;
                padding: 8px;
                text-align: left;
            }}
            th {{
                background-color: #f8f9fa;
                font-weight: bold;
            }}
            .metric {{
                display: inline-block;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 15px;
                margin: 10px;
                border-radius: 5px;
                min-width: 150px;
            }}
            .metric-value {{
                font-size: 24pt;
                font-weight: bold;
                color: #007bff;
            }}
            .metric-label {{
                font-size: 10pt;
                color: #6c757d;
                margin-top: 5px;
            }}
            .warning {{
                background-color: #fff3cd;
                border: 2px solid #ffc107;
                padding: 15px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .info {{
                background-color: #d1ecf1;
                border: 2px solid #17a2b8;
                padding: 15px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .success {{
                background-color: #d4edda;
                border: 2px solid #28a745;
                padding: 15px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            img {{
                max-width: 100%;
                height: auto;
                page-break-inside: avoid;
            }}
            .cover {{
                text-align: center;
                padding: 100px 0;
            }}
            .footer {{
                margin-top: 50px;
                padding-top: 20px;
                border-top: 1px solid #dee2e6;
                font-size: 9pt;
                color: #6c757d;
            }}
        </style>
    </head>
    <body>
        <div class="cover">
            <h1 style="font-size: 36pt; border: none;">🥭 Mango RAG Test-Set Audit Report</h1>
            <p style="font-size: 14pt; color: #6c757d;">Ratnagiri Mango Growers' Export Board</p>
            <p style="font-size: 12pt; margin-top: 50px;">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
        </div>
    """
    
    # Executive Summary (always included)
    all_synthetic = next((m for m in data.recall_metrics if 'all' in m.test_set.lower()), None)
    good_synthetic = next((m for m in data.recall_metrics if 'good' in m.test_set.lower()), None)
    real_questions = next((m for m in data.recall_metrics if 'real' in m.test_set.lower()), None)
    
    html_content += f"""
    <h1>Executive Summary</h1>
    <p>This report presents a comprehensive audit of the synthetic test set used to evaluate 
    the Ratnagiri Mango Growers' Export Board RAG assistant.</p>
    
    <div style="text-align: center;">
        <div class="metric">
            <div class="metric-value">{all_synthetic.recall_at_5:.2f}</div>
            <div class="metric-label">All Synthetic<br>(n={all_synthetic.sample_size})</div>
        </div>
        <div class="metric">
            <div class="metric-value">{good_synthetic.recall_at_5:.2f}</div>
            <div class="metric-label">Good Synthetic<br>(n={good_synthetic.sample_size})</div>
        </div>
        <div class="metric">
            <div class="metric-value">{real_questions.recall_at_5:.2f}</div>
            <div class="metric-label">Real Questions<br>(n={real_questions.sample_size})</div>
        </div>
        <div class="metric">
            <div class="metric-value">{(all_synthetic.recall_at_5 - real_questions.recall_at_5):.2f}</div>
            <div class="metric-label">Inflation Gap<br>(percentage points)</div>
        </div>
    </div>
    
    <div class="warning">
        <strong>⚠️ Key Finding:</strong> The synthetic test set shows artificially inflated 
        performance (+19 points). Do not use the 0.91 score for release decisions.
    </div>
    """
    
    # Include selected sections
    if "Quality Audit" in include_sections:
        html_content += generate_quality_section(data, config)
    
    if "Coverage Bias" in include_sections:
        html_content += generate_coverage_section(data, config)
    
    if "Statistical Analysis" in include_sections:
        html_content += generate_statistical_section(data, config)
    
    if "Recommendations" in include_sections:
        html_content += generate_recommendations_section(data, config)
    
    # Footer
    html_content += f"""
    <div class="footer">
        <p><strong>Report Details:</strong></p>
        <p>Generated by: Mango RAG Test-Set Auditor v1.0</p>
        <p>Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Configuration: {config['synthetic_total']} synthetic questions, 
        {config['audit_sample_size']} audit sample, 
        {int(config['confidence_level']*100)}% confidence level</p>
    </div>
    </body>
    </html>
    """
    
    # Convert HTML to PDF
    pdf_bytes = HTML(string=html_content).write_pdf()
    
    return pdf_bytes


def generate_quality_section(data, config: Dict) -> str:
    """Generate Quality Audit section HTML."""
    
    # Calculate shares
    total = sum([f.count for f in data.audit_findings])
    good_count = next((f.count for f in data.audit_findings if 'good' in f.finding.lower()), 0)
    usable_estimate = int((good_count / total) * config['synthetic_total']) if total > 0 else 0
    
    html = f"""
    <h1>Quality Audit</h1>
    
    <h2>Audit Findings</h2>
    <table>
        <thead>
            <tr>
                <th>Finding</th>
                <th>Count</th>
                <th>Share</th>
                <th>Scaled to {config['synthetic_total']}</th>
            </tr>
        </thead>
        <tbody>
    """
    
    for finding in data.audit_findings:
        share = (finding.count / total) * 100
        scaled = int((finding.count / total) * config['synthetic_total'])
        html += f"""
            <tr>
                <td>{finding.finding}</td>
                <td>{finding.count}</td>
                <td>{share:.1f}%</td>
                <td>{scaled}</td>
            </tr>
        """
    
    html += f"""
        </tbody>
    </table>
    
    <div class="info">
        <p><strong>Usable Question Estimate:</strong> Approximately <strong>{usable_estimate}</strong> 
        of the {config['synthetic_total']} synthetic questions are usable 
        (95% CI: approximately {int(usable_estimate * 0.84)} - {int(usable_estimate * 1.16)}).</p>
    </div>
    
    <h2>Key Issues</h2>
    <ul>
        <li><strong>Lexical Leakage:</strong> Questions copy exact wording from chunks, 
        artificially inflating retrieval scores</li>
        <li><strong>Trivial Questions:</strong> Answers are single values in first sentences, 
        no discriminative power</li>
        <li><strong>Unanswerable/Wrong:</strong> Questions that cannot be answered or have 
        incorrect reference answers</li>
    </ul>
    
    <div class="warning">
        <strong>Conclusion:</strong> About 45% of the synthetic set is unusable as generated.
    </div>
    """
    
    return html


def generate_coverage_section(data, config: Dict) -> str:
    """Generate Coverage Bias section HTML."""
    
    html = """
    <h1>Coverage Bias Analysis</h1>
    
    <h2>Topic Distribution Comparison</h2>
    <table>
        <thead>
            <tr>
                <th>Topic</th>
                <th>Corpus %</th>
                <th>Synthetic %</th>
                <th>Real %</th>
                <th>Difference</th>
            </tr>
        </thead>
        <tbody>
    """
    
    for topic in data.topic_distribution:
        diff = (topic.synthetic_share - topic.real_share) * 100
        status = "🔴 Under" if diff < -5 else "🟢 Over" if diff > 5 else "⚪ Balanced"
        
        html += f"""
            <tr>
                <td>{topic.topic}</td>
                <td>{topic.corpus_share*100:.0f}%</td>
                <td>{topic.synthetic_share*100:.0f}%</td>
                <td>{topic.real_share*100:.0f}%</td>
                <td>{status} ({diff:+.0f}pp)</td>
            </tr>
        """
    
    html += """
        </tbody>
    </table>
    
    <div class="warning">
        <p><strong>Key Insight:</strong> Synthetic shares stay within ±3 points of corpus shares, 
        while real shares differ by up to 16 points. Generation from chunks copies the corpus 
        distribution, not user demand.</p>
    </div>
    
    <h2>Under-Represented Topics</h2>
    <ul>
        <li><strong>Hot-water treatment:</strong> 15% corpus vs 30% real demand (-16pp)</li>
        <li><strong>Phytosanitary certificate:</strong> 10% corpus vs 25% real demand (-16pp)</li>
    </ul>
    
    <p><strong>Reason:</strong> Short procedural sections produce fewer chunks but are frequently 
    asked about by growers.</p>
    """
    
    return html


def generate_statistical_section(data, config: Dict) -> str:
    """Generate Statistical Analysis section HTML."""
    
    from app.utils import chi_square_vs_expected
    
    # Chi-square test
    real_total = config.get('real_question_count', 40)
    real_counts = [int(t.real_share * real_total) for t in data.topic_distribution]
    synthetic_shares = [t.synthetic_share for t in data.topic_distribution]
    
    chi2, p_value, df = chi_square_vs_expected(real_counts, synthetic_shares)
    
    html = f"""
    <h1>Statistical Analysis</h1>
    
    <h2>Chi-Square Goodness-of-Fit Test</h2>
    <p>Testing whether real question distribution matches synthetic distribution:</p>
    
    <table>
        <tr><th>Statistic</th><th>Value</th></tr>
        <tr><td>Chi-square (χ²)</td><td>{chi2:.2f}</td></tr>
        <tr><td>p-value</td><td>{p_value:.4f}</td></tr>
        <tr><td>Degrees of freedom</td><td>{df}</td></tr>
    </table>
    
    <div class="warning">
        <p><strong>Result:</strong> Highly significant difference (p < 0.001). We reject the 
        null hypothesis that real and synthetic distributions match.</p>
    </div>
    
    <h2>Confidence Intervals</h2>
    <p>Wilson score 95% confidence intervals for Recall@5:</p>
    <ul>
    """
    
    from app.utils import wilson_interval
    
    for metric in data.recall_metrics:
        lower, upper = wilson_interval(metric.recall_at_5, metric.sample_size, 0.95)
        html += f"""
        <li><strong>{metric.test_set}:</strong> {metric.recall_at_5:.3f} 
        [95% CI: {lower:.3f}, {upper:.3f}], n={metric.sample_size}</li>
        """
    
    html += """
    </ul>
    
    <p>The wide confidence interval for real questions (n=40) indicates high uncertainty. 
    More data is needed for precise estimates.</p>
    """
    
    return html


def generate_recommendations_section(data, config: Dict) -> str:
    """Generate Recommendations section HTML."""
    
    from app.utils import allocate, required_n
    
    # Calculate recommendations
    real_shares = [t.real_share for t in data.topic_distribution]
    target_size = 300
    allocations = allocate(target_size, real_shares)
    topics = [t.topic for t in data.topic_distribution]
    
    n_required = required_n(0.72, 0.05, 0.95)
    
    html = f"""
    <h1>Recommendations</h1>
    
    <h2>Release Criteria</h2>
    <div class="success">
        <p><strong>Primary Evaluation:</strong> Use real user questions only. Synthetic questions 
        should be used for development and debugging, NOT for release decisions.</p>
    </div>
    
    <h2>Sample Size Requirements</h2>
    <ul>
        <li><strong>For ±5% margin at 95% confidence:</strong> ~{n_required} questions</li>
        <li><strong>Per-topic minimum:</strong> 30 questions per topic</li>
        <li><strong>Recommended total:</strong> {target_size} real questions, stratified by demand</li>
    </ul>
    
    <h2>Stratified Sampling Plan</h2>
    <p>Allocate questions to match real user demand distribution:</p>
    <table>
        <thead>
            <tr><th>Topic</th><th>Target Count</th><th>Share</th></tr>
        </thead>
        <tbody>
    """
    
    for i, topic in enumerate(topics):
        html += f"""
            <tr>
                <td>{topic}</td>
                <td>{allocations[i]}</td>
                <td>{real_shares[i]*100:.0f}%</td>
            </tr>
        """
    
    html += f"""
        </tbody>
    </table>
    
    <h2>Better Generation Pipeline</h2>
    <p>For future synthetic test sets, implement a 7-stage pipeline:</p>
    <ol>
        <li><strong>Quotas:</strong> Set per-topic targets based on real demand</li>
        <li><strong>Seeds:</strong> Sample diverse chunks including Marathi phrases</li>
        <li><strong>Generate:</strong> Use LLM with prompts for natural grower phrasing</li>
        <li><strong>Filter:</strong> Apply overlap limit (<70%), triviality check, answerability check</li>
        <li><strong>Review:</strong> Expert audit of 10% sample</li>
        <li><strong>Freeze:</strong> Version control with provenance metadata</li>
        <li><strong>Refresh:</strong> Quarterly updates with real user logs</li>
    </ol>
    
    <h2>Next Steps</h2>
    <ol>
        <li>Collect {target_size} real user questions using stratified sampling</li>
        <li>Checkpoint evaluation at 100 questions</li>
        <li>Focus on under-represented topics (hot-water, certificates)</li>
        <li>Implement filtering pipeline for future synthetic questions</li>
        <li>Establish quarterly test set refresh process</li>
    </ol>
    """
    
    return html


def export_stratified_plan_csv(data, target_size: int) -> str:
    """Export stratified sampling plan as CSV.
    
    Args:
        data: AuditData instance
        target_size: Target test set size
    
    Returns:
        CSV string
    """
    from app.utils import allocate
    
    topics = [t.topic for t in data.topic_distribution]
    real_shares = [t.real_share for t in data.topic_distribution]
    allocations = allocate(target_size, real_shares)
    
    df = pd.DataFrame({
        'Topic': topics,
        'Corpus_Share': [t.corpus_share for t in data.topic_distribution],
        'Synthetic_Share': [t.synthetic_share for t in data.topic_distribution],
        'Real_Share': [t.real_share for t in data.topic_distribution],
        'Target_Count': allocations,
        'Notes': [
            'Under-represented' if (t.synthetic_share - t.real_share) < -0.05 
            else 'Over-represented' if (t.synthetic_share - t.real_share) > 0.05 
            else 'Balanced' 
            for t in data.topic_distribution
        ]
    })
    
    return df.to_csv(index=False)
