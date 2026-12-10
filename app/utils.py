"""
Statistical utilities for Mango RAG Test-Set Auditor.

This module provides statistical functions for confidence interval calculation,
sample size estimation, chi-square testing, and lexical overlap analysis.
"""

from typing import List, Tuple
import scipy.stats


def chi_square_vs_expected(
    observed_counts: List[int], 
    expected_shares: List[float]
) -> Tuple[float, float, int]:
    """
    Perform chi-square goodness-of-fit test comparing observed counts against expected distribution.
    
    This function tests whether observed frequencies match an expected distribution.
    It calculates expected counts from the total observations and expected shares,
    then computes the chi-square statistic using scipy.stats.chisquare.
    
    Formula:
        Expected count for category i: E_i = N × expected_shares[i]
        where N = sum(observed_counts)
        
        Chi-square statistic: χ² = Σ[(O_i - E_i)² / E_i]
        where O_i = observed_counts[i], E_i = expected counts[i]
        
        Degrees of freedom: df = k - 1
        where k = number of categories
    
    Args:
        observed_counts: List of observed frequencies (counts) for each category.
                        Must be non-negative integers.
        expected_shares: List of expected proportions for each category.
                        Must sum to 1.0 and all values must be in range [0, 1].
                        Must have the same length as observed_counts.
    
    Returns:
        Tuple of (chi2_statistic, p_value, degrees_of_freedom):
            - chi2_statistic: The computed chi-square test statistic
            - p_value: The p-value for the test (probability of observing 
                      this or more extreme result under null hypothesis)
            - degrees_of_freedom: Number of degrees of freedom (k - 1)
    
    Raises:
        ValueError: If inputs are invalid (mismatched lengths, shares don't sum to 1.0,
                   observed counts are negative, etc.)
    
    Example:
        Test whether real user questions match the synthetic distribution:
        
        >>> observed = [12, 10, 4, 10, 4]  # Real question counts per topic
        >>> expected = [0.14, 0.38, 0.21, 0.09, 0.18]  # Synthetic distribution
        >>> chi2, p, df = chi_square_vs_expected(observed, expected)
        >>> print(f"χ² = {chi2:.2f}, p = {p:.4f}, df = {df}")
        χ² = 24.20, p = 0.0001, df = 4
        
        The low p-value indicates significant difference between distributions.
    
    Statistical Interpretation:
        - p < 0.05: Significant difference (reject null hypothesis that 
                    distributions match)
        - p ≥ 0.05: No significant difference detected (fail to reject null)
        
        For coverage bias analysis, a low p-value indicates that real user
        questions have a different topic distribution than synthetic questions,
        suggesting the synthetic set doesn't represent actual usage patterns.
    
    References:
        - scipy.stats.chisquare documentation
        - Pearson's chi-squared test: https://en.wikipedia.org/wiki/Chi-squared_test
    """
    # Validate inputs
    if len(observed_counts) != len(expected_shares):
        raise ValueError(
            f"observed_counts and expected_shares must have the same length. "
            f"Got {len(observed_counts)} observed counts and {len(expected_shares)} expected shares."
        )
    
    if len(observed_counts) == 0:
        raise ValueError("observed_counts and expected_shares cannot be empty")
    
    # Validate observed counts are non-negative
    if any(count < 0 for count in observed_counts):
        raise ValueError("All observed counts must be non-negative")
    
    # Validate expected shares are in valid range
    if any(share < 0 or share > 1 for share in expected_shares):
        raise ValueError("All expected shares must be between 0 and 1")
    
    # Validate expected shares sum to approximately 1.0
    shares_sum = sum(expected_shares)
    tolerance = 0.01
    if abs(shares_sum - 1.0) > tolerance:
        raise ValueError(
            f"expected_shares must sum to 1.0 (±{tolerance}). "
            f"Got sum = {shares_sum:.4f}"
        )
    
    # Calculate total observations
    total = sum(observed_counts)
    
    if total == 0:
        raise ValueError("Sum of observed_counts must be greater than 0")
    
    # Calculate expected counts: E_i = N × expected_shares[i]
    expected_counts = [total * share for share in expected_shares]
    
    # Validate no expected count is too small (rule of thumb: all should be ≥ 5)
    # We issue a warning through the ValueError if any expected count < 1
    if any(exp_count < 1 for exp_count in expected_counts):
        raise ValueError(
            "Some expected counts are less than 1. Chi-square test may not be valid. "
            "Consider combining categories or collecting more data."
        )
    
    # Perform chi-square goodness-of-fit test
    # scipy.stats.chisquare returns (chi2_statistic, p_value)
    chi2_statistic, p_value = scipy.stats.chisquare(
        f_obs=observed_counts,
        f_exp=expected_counts
    )
    
    # Calculate degrees of freedom: k - 1
    degrees_of_freedom = len(observed_counts) - 1
    
    return (chi2_statistic, p_value, degrees_of_freedom)


def wilson_interval(p: float, n: int, conf: float = 0.95) -> Tuple[float, float]:
    """Calculate Wilson score confidence interval for binomial proportion.
    
    The Wilson score interval provides better coverage properties than the normal
    approximation, especially for small sample sizes and extreme proportions (near 0 or 1).
    
    Args:
        p: Observed proportion (between 0.0 and 1.0)
        n: Sample size (positive integer)
        conf: Confidence level (between 0.80 and 0.999, default 0.95)
    
    Returns:
        Tuple of (lower_bound, upper_bound) where both are floats between 0.0 and 1.0
    
    Formula:
        The Wilson score interval is calculated as:
        
        center = (p̂ + z²/2n) / (1 + z²/n)
        margin = z × √(p̂(1-p̂)/n + z²/4n²) / (1 + z²/n)
        
        where:
        - p̂ is the observed proportion
        - z is the standard normal quantile for the confidence level
        - n is the sample size
        
        lower_bound = center - margin
        upper_bound = center + margin
    
    Edge Cases:
        - When p=0: returns (0.0, upper_bound)
        - When p=1: returns (lower_bound, 1.0)
        - When n is very small: interval may be wide but still valid
    
    Reference:
        Wilson, E. B. (1927). "Probable inference, the law of succession, and statistical
        inference". Journal of the American Statistical Association, 22(158), 209-212.
    
    Example:
        >>> wilson_interval(0.55, 120, 0.95)
        (0.459..., 0.638...)
        
        This means: with 95% confidence, the true proportion lies between 46% and 64%.
    """
    # Input validation
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"Proportion p must be between 0 and 1, got {p}")
    if n <= 0:
        raise ValueError(f"Sample size n must be positive, got {n}")
    if not 0.80 <= conf <= 0.999:
        raise ValueError(f"Confidence level must be between 0.80 and 0.999, got {conf}")
    
    # Calculate z-score for the confidence level
    # For 95% confidence, we want the 97.5th percentile (two-tailed)
    alpha = 1 - conf
    z = scipy.stats.norm.ppf(1 - alpha / 2)
    
    # Handle edge cases for extreme proportions
    if p == 0.0:
        # When no successes observed, lower bound is 0
        # Upper bound uses the standard formula
        center = z**2 / (2 * n) / (1 + z**2 / n)
        margin = z * (z**2 / (4 * n**2))**0.5 / (1 + z**2 / n)
        return (0.0, min(1.0, center + margin))
    
    if p == 1.0:
        # When all successes observed, upper bound is 1
        # Lower bound uses the standard formula
        center = (p + z**2 / (2 * n)) / (1 + z**2 / n)
        margin = z * (p * (1 - p) / n + z**2 / (4 * n**2))**0.5 / (1 + z**2 / n)
        return (max(0.0, center - margin), 1.0)
    
    # Standard Wilson score calculation
    z_squared = z**2
    denominator = 1 + z_squared / n
    
    center = (p + z_squared / (2 * n)) / denominator
    
    # Calculate margin
    variance_term = p * (1 - p) / n + z_squared / (4 * n**2)
    margin = z * (variance_term**0.5) / denominator
    
    lower = center - margin
    upper = center + margin
    
    # Ensure bounds are within [0, 1]
    lower = max(0.0, lower)
    upper = min(1.0, upper)
    
    return (lower, upper)


def overlap_metrics(question: str, chunk: str) -> dict:
    """
    Calculate lexical overlap between question and chunk for leakage detection.
    
    This function helps identify synthetic questions that contain exact or near-exact
    wording from the source chunks, which artificially inflates retrieval metrics.
    
    Args:
        question: Question text to analyze
        chunk: Chunk text to compare against
    
    Returns:
        Dictionary containing:
        - word_overlap: Jaccard similarity (0.0-1.0) - ratio of question words found in chunk
        - longest_run: Integer count of longest consecutive word sequence shared between texts
        - tfidf_rank: Placeholder simulated rank (1-10 scale) of chunk based on TF-IDF
        
    Metrics explained:
        - word_overlap: Measures what fraction of question words appear in the chunk.
          High overlap (>0.7) indicates potential leakage where the question copies
          wording from the chunk. Example: Leaky questions typically have 70%+ overlap,
          while realistic questions have <30% overlap.
          
        - longest_run: Finds the longest sequence of consecutive words that appear in
          both question and chunk. Long runs (>4 words) indicate verbatim copying.
          Example: "What temperature must mangoes undergo" = 5-word run from chunk.
          
        - tfidf_rank: Simulated rank (placeholder) showing where the gold chunk would
          appear in TF-IDF ranking. Lower ranks (1-3) are realistic, while rank 1 with
          high overlap indicates artificial inflation.
    
    Algorithm:
        1. Tokenize both texts: lowercase, remove punctuation, split on whitespace
        2. Calculate Jaccard similarity: |Q ∩ C| / |Q ∪ C|
        3. Find longest consecutive matching word sequence using sliding window
        4. Assign placeholder TF-IDF rank (simplified scoring: high overlap → rank 1)
    
    Example:
        >>> question = "What is the hot water treatment temperature?"
        >>> chunk = "Hot water treatment at 46.1°C for 90 minutes kills fruit fly larvae."
        >>> metrics = overlap_metrics(question, chunk)
        >>> metrics['word_overlap']  # ~0.5 (high overlap)
        >>> metrics['longest_run']   # 3 ("hot water treatment")
        >>> metrics['tfidf_rank']    # 1 (high relevance)
    """
    import re
    
    # Tokenize and normalize text: lowercase, remove punctuation, split on whitespace
    def tokenize(text: str) -> list:
        # Convert to lowercase
        text = text.lower()
        # Remove punctuation using regex
        text = re.sub(r'[^\w\s]', '', text)
        # Split on whitespace
        tokens = text.split()
        return tokens
    
    question_tokens = tokenize(question)
    chunk_tokens = tokenize(chunk)
    
    # Edge case: empty inputs
    if not question_tokens or not chunk_tokens:
        return {
            'word_overlap': 0.0,
            'longest_run': 0,
            'tfidf_rank': 10
        }
    
    # Calculate word_overlap using Jaccard similarity
    question_set = set(question_tokens)
    chunk_set = set(chunk_tokens)
    
    intersection = question_set & chunk_set
    union = question_set | chunk_set
    
    word_overlap = len(intersection) / len(union) if union else 0.0
    
    # Calculate longest_run: longest consecutive sequence of matching words
    longest_run = 0
    
    for i in range(len(question_tokens)):
        for j in range(len(chunk_tokens)):
            # Try to extend match from positions i and j
            run_length = 0
            while (i + run_length < len(question_tokens) and 
                   j + run_length < len(chunk_tokens) and
                   question_tokens[i + run_length] == chunk_tokens[j + run_length]):
                run_length += 1
            
            longest_run = max(longest_run, run_length)
    
    # Calculate tfidf_rank: simulated rank (1-10 scale) based on overlap
    # This is a placeholder implementation
    # Higher overlap and longer runs suggest the chunk would rank higher (lower rank number)
    if word_overlap > 0.7:
        tfidf_rank = 1
    elif word_overlap > 0.5:
        tfidf_rank = 2
    elif word_overlap > 0.3:
        tfidf_rank = 3
    elif word_overlap > 0.2:
        tfidf_rank = 5
    elif word_overlap > 0.1:
        tfidf_rank = 7
    else:
        tfidf_rank = 10
    
    # Adjust rank based on longest run
    if longest_run > 5:
        tfidf_rank = max(1, tfidf_rank - 2)
    elif longest_run > 3:
        tfidf_rank = max(1, tfidf_rank - 1)
    
    return {
        'word_overlap': round(word_overlap, 3),
        'longest_run': longest_run,
        'tfidf_rank': tfidf_rank
    }


def allocate(total: int, shares: List[float]) -> List[int]:
    """Allocate integer quotas using largest-remainder (Hamilton) method.
    
    This function ensures that integer allocations sum exactly to the total
    by using the largest-remainder rounding method. This is essential for
    stratified sampling where the sum must be exact.
    
    Algorithm:
        1. Compute exact quotas: quota[i] = total × shares[i]
        2. Assign floor(quota[i]) to each category
        3. Calculate remainder items: total - sum(floor values)
        4. Distribute remainder items one by one to categories with
           largest fractional parts
    
    Args:
        total: Total items to allocate (must be non-negative integer)
        shares: List of proportions (must sum to 1.0 within tolerance)
    
    Returns:
        List of integer allocations that sum exactly to total
    
    Raises:
        ValueError: If total is negative, shares is empty, or shares don't sum to 1.0
    
    Examples:
        >>> allocate(300, [0.30, 0.25, 0.10, 0.25, 0.10])
        [90, 75, 30, 75, 30]
        
        >>> allocate(10, [0.33, 0.33, 0.34])
        [3, 3, 4]
        
        >>> allocate(0, [0.5, 0.5])
        [0, 0]
    """
    # Input validation
    if total < 0:
        raise ValueError(f"Total must be non-negative, got {total}")
    
    if not shares:
        raise ValueError("Shares list cannot be empty")
    
    # Check that shares sum to 1.0 within tolerance
    shares_sum = sum(shares)
    tolerance = 1e-6
    if abs(shares_sum - 1.0) > tolerance:
        raise ValueError(
            f"Shares must sum to 1.0 (got {shares_sum:.10f}). "
            f"Difference: {abs(shares_sum - 1.0):.10f}"
        )
    
    # Handle edge case: total is 0
    if total == 0:
        return [0] * len(shares)
    
    # Step 1: Compute exact quotas
    exact_quotas = [total * share for share in shares]
    
    # Step 2: Assign integer parts (floor)
    allocations = [int(quota) for quota in exact_quotas]
    
    # Step 3: Calculate fractional parts
    fractional_parts = [quota - int(quota) for quota in exact_quotas]
    
    # Step 4: Calculate remainder to distribute
    remainder = total - sum(allocations)
    
    # Step 5: Distribute remainder to categories with largest fractional parts
    # Create list of (index, fractional_part) tuples and sort by fractional part descending
    indexed_fractions = list(enumerate(fractional_parts))
    indexed_fractions.sort(key=lambda x: x[1], reverse=True)
    
    # Give one extra item to the top 'remainder' categories
    for i in range(remainder):
        idx = indexed_fractions[i][0]
        allocations[idx] += 1
    
    # Validation: ensure sum equals total exactly
    assert sum(allocations) == total, f"Allocation sum {sum(allocations)} != total {total}"
    
    return allocations


def required_n(p: float, margin: float, conf: float = 0.95) -> int:
    """Calculate required sample size for binomial proportion estimation.
    
    Computes the minimum sample size needed to estimate a population proportion
    with a specified margin of error and confidence level.
    
    Formula:
        n = z² · p(1-p) / e²
        
        where:
        - z is the standard normal quantile for the confidence level
        - p is the expected proportion (use 0.5 for maximum sample size)
        - e is the margin of error (half-width of confidence interval)
    
    Args:
        p: Expected proportion (between 0.0 and 1.0). Use 0.5 for conservative estimate.
        margin: Desired margin of error (e.g., 0.05 for ±5%)
        conf: Confidence level (default 0.95 for 95% confidence)
    
    Returns:
        Integer sample size (rounded up to next whole number)
    
    Raises:
        ValueError: If inputs are out of valid ranges
    
    Examples:
        >>> required_n(0.72, 0.05, 0.95)
        310
        
        >>> required_n(0.5, 0.10, 0.95)  # Conservative estimate with ±10% margin
        96
        
        >>> required_n(0.72, 0.07, 0.95)
        158
    
    Notes:
        - Using p=0.5 gives the maximum (most conservative) sample size
        - Smaller margins require larger samples (n ∝ 1/e²)
        - Higher confidence levels require larger samples
        - For recall metrics around 0.7 with ±5% margin at 95% confidence,
          approximately 310 questions are needed
    """
    import math
    
    # Input validation
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"Proportion p must be between 0 and 1, got {p}")
    
    if margin <= 0:
        raise ValueError(f"Margin must be positive, got {margin}")
    
    if margin >= 1.0:
        raise ValueError(f"Margin must be less than 1.0, got {margin}")
    
    if not 0.80 <= conf <= 0.999:
        raise ValueError(f"Confidence level must be between 0.80 and 0.999, got {conf}")
    
    # Calculate z-score for the confidence level
    alpha = 1 - conf
    z = scipy.stats.norm.ppf(1 - alpha / 2)
    
    # Handle edge cases where p is 0 or 1
    if p == 0.0 or p == 1.0:
        # When p is 0 or 1, variance is 0, so we use p=0.5 (most conservative)
        p = 0.5
    
    # Calculate required sample size
    # n = z² · p(1-p) / e²
    n = (z ** 2) * p * (1 - p) / (margin ** 2)
    
    # Round up to next integer
    n_rounded = math.ceil(n)
    
    return n_rounded
