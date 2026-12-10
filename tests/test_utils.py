"""
Unit tests for statistical utility functions.

Tests Wilson confidence intervals, stratified allocation, sample size estimation,
chi-square tests, and overlap metrics.
"""

import pytest
from app.utils import chi_square_vs_expected


class TestChiSquareVsExpected:
    """Tests for chi_square_vs_expected function."""
    
    def test_example_from_spec(self):
        """Test with the example from the design specification."""
        # Example from spec: 40 real questions distributed across 5 topics
        observed = [12, 10, 4, 10, 4]
        expected = [0.14, 0.38, 0.21, 0.09, 0.18]
        
        chi2, p_value, df = chi_square_vs_expected(observed, expected)
        
        # Verify degrees of freedom
        assert df == 4, f"Expected df=4, got {df}"
        
        # Verify chi-square statistic is approximately 24.2
        assert 23.0 < chi2 < 25.0, f"Expected chi2 ≈ 24.2, got {chi2:.2f}"
        
        # Verify p-value is very small (< 0.001)
        assert p_value < 0.001, f"Expected p < 0.001, got {p_value:.4f}"
    
    def test_perfect_match(self):
        """Test when observed perfectly matches expected distribution."""
        # 100 observations, perfectly matching expected shares
        observed = [14, 38, 21, 9, 18]  # Exactly matches expected × 100
        expected = [0.14, 0.38, 0.21, 0.09, 0.18]
        
        chi2, p_value, df = chi_square_vs_expected(observed, expected)
        
        # Chi-square should be very close to 0 for perfect match
        assert chi2 < 0.01, f"Expected chi2 ≈ 0, got {chi2:.4f}"
        
        # P-value should be very high (close to 1) for perfect match
        assert p_value > 0.99, f"Expected p ≈ 1.0, got {p_value:.4f}"
        
        assert df == 4
    
    def test_return_types(self):
        """Test that return values have correct types."""
        observed = [12, 10, 4, 10, 4]
        expected = [0.14, 0.38, 0.21, 0.09, 0.18]
        
        result = chi_square_vs_expected(observed, expected)
        
        assert isinstance(result, tuple), "Result should be a tuple"
        assert len(result) == 3, "Result should have 3 elements"
        
        chi2, p_value, df = result
        
        assert isinstance(chi2, float), "chi2 should be float"
        assert isinstance(p_value, float), "p_value should be float"
        assert isinstance(df, int), "df should be int"
