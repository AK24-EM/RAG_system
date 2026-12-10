"""
Chart creation functions for the Mango RAG Test-Set Auditor.

This module provides Plotly chart templates with consistent styling and theming.
"""

import plotly.graph_objects as go
import plotly.express as px
from typing import List, Dict

# Color scheme constants
COLOR_GOOD = "#28a745"      # Green
COLOR_AMBER = "#ffc107"     # Amber/Yellow
COLOR_RED = "#dc3545"       # Red
COLOR_BLUE = "#007bff"      # Blue  
COLOR_PURPLE = "#6f42c1"    # Purple
COLOR_GREY = "#6c757d"      # Grey

# Color mapping for different data types
COLORS = {
    'good': COLOR_GOOD,
    'leaky': COLOR_AMBER,
    'trivial': COLOR_AMBER,
    'unanswerable': COLOR_RED,
    'wrong': COLOR_RED,
    'synthetic': COLOR_BLUE,
    'real': COLOR_PURPLE,
    'corpus': COLOR_GREY,
    'defect': COLOR_RED,
    'usable': COLOR_GOOD
}


def create_donut_chart(labels: List[str], values: List[int], colors: List[str] = None, title: str = "") -> go.Figure:
    """Create a donut chart for categorical data visualization.
    
    Args:
        labels: Category labels
        values: Values for each category
        colors: Optional list of colors (uses default mapping if None)
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    if colors is None:
        # Map labels to colors (handle case-insensitive matching)
        colors = [COLORS.get(label.lower(), COLOR_GREY) for label in labels]
    
    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.4,
        marker=dict(colors=colors),
        textinfo='label+percent',
        textposition='outside',
        hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>'
    )])
    
    fig.update_layout(
        title=title,
        showlegend=True,
        height=400,
        margin=dict(t=50, b=50, l=50, r=50)
    )
    
    return fig


def create_stacked_bar(categories: List[str], values_dict: Dict[str, List[int]], 
                       colors_dict: Dict[str, str] = None, title: str = "",
                       horizontal: bool = False) -> go.Figure:
    """Create a stacked bar chart.
    
    Args:
        categories: X-axis categories
        values_dict: Dictionary mapping stack names to value lists
        colors_dict: Optional dictionary mapping stack names to colors
        title: Chart title
        horizontal: If True, creates horizontal bars
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    for stack_name, values in values_dict.items():
        color = colors_dict.get(stack_name, COLOR_GREY) if colors_dict else COLORS.get(stack_name.lower(), COLOR_GREY)
        
        if horizontal:
            fig.add_trace(go.Bar(
                name=stack_name.capitalize(),
                y=categories,
                x=values,
                orientation='h',
                marker_color=color,
                hovertemplate='<b>%{y}</b><br>%{fullData.name}: %{x}<extra></extra>'
            ))
        else:
            fig.add_trace(go.Bar(
                name=stack_name.capitalize(),
                x=categories,
                y=values,
                marker_color=color,
                hovertemplate='<b>%{x}</b><br>%{fullData.name}: %{y}<extra></extra>'
            ))
    
    fig.update_layout(
        title=title,
        barmode='stack',
        showlegend=True,
        height=400,
        xaxis_title="Category" if not horizontal else "Count",
        yaxis_title="Count" if not horizontal else "Category",
        margin=dict(t=50, b=50, l=50, r=50)
    )
    
    return fig


def create_waterfall_chart(stages: List[str], values: List[float], title: str = "") -> go.Figure:
    """Create a waterfall chart showing cumulative changes.
    
    Args:
        stages: Stage labels
        values: Values for each stage (absolute for first, deltas for rest)
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure(go.Waterfall(
        x=stages,
        y=values,
        textposition="outside",
        text=[f"{v:+.2f}" if i > 0 else f"{v:.2f}" for i, v in enumerate(values)],
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        decreasing={"marker": {"color": COLOR_RED}},
        increasing={"marker": {"color": COLOR_GOOD}},
        totals={"marker": {"color": COLOR_BLUE}},
        hovertemplate='<b>%{x}</b><br>Value: %{y:.3f}<extra></extra>'
    ))
    
    fig.update_layout(
        title=title,
        showlegend=False,
        height=400,
        xaxis_title="Stage",
        yaxis_title="Recall@5",
        margin=dict(t=50, b=50, l=50, r=50)
    )
    
    return fig


def create_error_bar_chart(test_sets: List[str], recalls: List[float], 
                           lower_bounds: List[float], upper_bounds: List[float],
                           sample_sizes: List[int], title: str = "") -> go.Figure:
    """Create error bar chart with confidence intervals.
    
    Args:
        test_sets: Names of test sets
        recalls: Recall values
        lower_bounds: Lower CI bounds
        upper_bounds: Upper CI bounds
        sample_sizes: Sample sizes for each test set
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    # Calculate error values (distance from center)
    errors_lower = [recall - lower for recall, lower in zip(recalls, lower_bounds)]
    errors_upper = [upper - recall for recall, upper in zip(recalls, upper_bounds)]
    
    colors_map = {
        'synthetic': COLOR_BLUE,
        'good': COLOR_GOOD,
        'real': COLOR_PURPLE
    }
    colors = [colors_map.get(ts.lower().split()[0], COLOR_GREY) for ts in test_sets]
    
    fig = go.Figure()
    
    for i, (test_set, recall, err_lower, err_upper, n, color) in enumerate(
        zip(test_sets, recalls, errors_lower, errors_upper, sample_sizes, colors)
    ):
        fig.add_trace(go.Scatter(
            x=[test_set],
            y=[recall],
            error_y=dict(
                type='data',
                symmetric=False,
                array=[err_upper],
                arrayminus=[err_lower],
                width=10,
                thickness=2
            ),
            mode='markers',
            marker=dict(size=12, color=color),
            name=test_set,
            hovertemplate=f'<b>{test_set}</b><br>Recall: {recall:.3f}<br>95% CI: [{lower_bounds[i]:.3f}, {upper_bounds[i]:.3f}]<br>n = {n}<extra></extra>'
        ))
    
    fig.update_layout(
        title=title,
        showlegend=False,
        height=400,
        xaxis_title="Test Set",
        yaxis_title="Recall@5",
        yaxis_range=[0, 1],
        margin=dict(t=50, b=50, l=100, r=50)
    )
    
    return fig


def create_grouped_bar_chart(topics: List[str], distributions: Dict[str, List[float]], 
                             title: str = "") -> go.Figure:
    """Create grouped bar chart for comparing distributions.
    
    Args:
        topics: Topic names
        distributions: Dictionary mapping distribution names to share lists
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    colors_map = {
        'corpus': COLOR_GREY,
        'synthetic': COLOR_BLUE,
        'real': COLOR_PURPLE
    }
    
    for dist_name, shares in distributions.items():
        fig.add_trace(go.Bar(
            name=dist_name.capitalize(),
            x=topics,
            y=shares,
            marker_color=colors_map.get(dist_name.lower(), COLOR_GREY),
            hovertemplate='<b>%{x}</b><br>%{fullData.name}: %{y:.1%}<extra></extra>'
        ))
    
    fig.update_layout(
        title=title,
        barmode='group',
        showlegend=True,
        height=400,
        xaxis_title="Topic",
        yaxis_title="Share",
        yaxis_tickformat='.0%',
        margin=dict(t=50, b=100, l=50, r=50),
        xaxis_tickangle=-45
    )
    
    return fig


def create_diverging_bar_chart(topics: List[str], differences: List[float], title: str = "") -> go.Figure:
    """Create diverging bar chart showing differences from baseline.
    
    Args:
        topics: Topic names
        differences: Difference values (can be positive or negative)
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    # Color bars based on sign (negative = under-represented, positive = over-represented)
    colors = [COLOR_RED if diff < 0 else COLOR_GOOD for diff in differences]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=differences,
        y=topics,
        orientation='h',
        marker_color=colors,
        text=[f"{diff:+.0f}pp" for diff in differences],
        textposition='outside',
        hovertemplate='<b>%{y}</b><br>Difference: %{x:+.1f} percentage points<extra></extra>'
    ))
    
    fig.update_layout(
        title=title,
        showlegend=False,
        height=400,
        xaxis_title="Difference (Synthetic - Real), percentage points",
        yaxis_title="Topic",
        margin=dict(t=50, b=50, l=200, r=50),
        xaxis_zeroline=True,
        xaxis_zerolinewidth=2,
        xaxis_zerolinecolor='black'
    )
    
    return fig


def create_funnel_chart(stages: List[str], values: List[int], title: str = "") -> go.Figure:
    """Create funnel chart showing progression through stages.
    
    Args:
        stages: Stage names
        values: Values at each stage
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    fig.add_trace(go.Funnel(
        y=stages,
        x=values,
        textposition="inside",
        textinfo="value+percent previous",
        marker=dict(color=COLOR_BLUE),
        hovertemplate='<b>%{y}</b><br>Count: %{x}<br>Pass rate: %{percentPrevious}<extra></extra>'
    ))
    
    fig.update_layout(
        title=title,
        showlegend=False,
        height=500,
        margin=dict(t=50, b=50, l=200, r=50)
    )
    
    return fig


def create_sample_size_curve(margins: List[float], sample_sizes: List[int], 
                            current_margin: float = None, title: str = "") -> go.Figure:
    """Create curve showing sample size vs margin of error.
    
    Args:
        margins: List of margin values (0-1)
        sample_sizes: Corresponding sample sizes
        current_margin: Optional current margin to highlight
        title: Chart title
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=[m * 100 for m in margins],  # Convert to percentage
        y=sample_sizes,
        mode='lines+markers',
        line=dict(color=COLOR_BLUE, width=2),
        marker=dict(size=6),
        hovertemplate='Margin: ±%{x:.1f}%<br>Sample size: %{y}<extra></extra>'
    ))
    
    # Highlight current margin if provided
    if current_margin is not None:
        current_n = sample_sizes[margins.index(current_margin)]
        fig.add_trace(go.Scatter(
            x=[current_margin * 100],
            y=[current_n],
            mode='markers',
            marker=dict(size=12, color=COLOR_RED, symbol='star'),
            name='Current',
            hovertemplate=f'Current: ±{current_margin*100:.1f}%<br>n = {current_n}<extra></extra>'
        ))
    
    fig.update_layout(
        title=title,
        showlegend=False,
        height=400,
        xaxis_title="Margin of Error (±%)",
        yaxis_title="Required Sample Size",
        xaxis_range=[min(margins)*100 - 1, max(margins)*100 + 1],
        margin=dict(t=50, b=50, l=50, r=50)
    )
    
    return fig


def apply_common_theme(fig: go.Figure) -> go.Figure:
    """Apply common theming to a Plotly figure.
    
    Args:
        fig: Plotly Figure object
    
    Returns:
        Updated Figure with common theme applied
    """
    fig.update_layout(
        font=dict(family="Arial, sans-serif", size=12),
        plot_bgcolor='white',
        paper_bgcolor='white',
        hoverlabel=dict(bgcolor="white", font_size=12),
        title_font_size=16,
        title_font_color='#333333'
    )
    
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#E5E5E5',
        showline=True,
        linewidth=1,
        linecolor='#CCCCCC'
    )
    
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#E5E5E5',
        showline=True,
        linewidth=1,
        linecolor='#CCCCCC'
    )
    
    return fig
