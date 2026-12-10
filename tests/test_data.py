"""
Unit tests for data.py module.

Tests cover default data loading, data model validation, and schema enforcement.
"""

import pytest
from app.data import (
    AuditData,
    AuditFindings,
    TopicDistribution,
    RecallMetrics,
    get_default_data
)


class TestGetDefaultData:
    """Tests for get_default_data() function."""
    
    def test_returns_valid_audit_data_instance(self):
        """Test that get_default_data() returns a valid AuditData instance."""
        data = get_default_data()
        assert isinstance(data, AuditData)
    
    def test_audit_findings_sum_to_120(self):
        """Test that audit findings sum to audit_sample_size (120)."""
        data = get_default_data()
        total_findings = sum(f.count for f in data.audit_findings)
        assert total_findings == 120
        assert total_findings == data.audit_sample_size
    
    def test_has_five_audit_findings(self):
        """Test that there are exactly 5 audit finding categories."""
        data = get_default_data()
        assert len(data.audit_findings) == 5
    
    def test_audit_findings_match_table_105_1(self):
        """Test that audit findings match Table 105.1 values."""
        data = get_default_data()
        
        # Create a dict for easier lookup
        findings_dict = {f.finding: f.count for f in data.audit_findings}
        
        # Verify values from Table 105.1
        assert findings_dict["Good questions"] == 66
        assert findings_dict["Lexical leakage"] == 22
        assert findings_dict["Trivial questions"] == 14
        assert findings_dict["Unanswerable/ambiguous"] == 9
        assert findings_dict["Wrong reference answer"] == 9
    
    def test_has_five_topics(self):
        """Test that there are exactly 5 topics."""
        data = get_default_data()
        assert len(data.topic_distribution) == 5
    
    def test_topic_shares_sum_to_one(self):
        """Test that corpus, synthetic, and real shares each sum to 1.0."""
        data = get_default_data()
        
        corpus_sum = sum(t.corpus_share for t in data.topic_distribution)
        synthetic_sum = sum(t.synthetic_share for t in data.topic_distribution)
        real_sum = sum(t.real_share for t in data.topic_distribution)
        
        # Allow small floating point tolerance
        assert abs(corpus_sum - 1.0) < 0.01
        assert abs(synthetic_sum - 1.0) < 0.01
        assert abs(real_sum - 1.0) < 0.01
    
    def test_topics_match_table_105_2(self):
        """Test that topic distributions match Table 105.2 values."""
        data = get_default_data()
        
        # Create a dict for easier lookup
        topics_dict = {t.topic: t for t in data.topic_distribution}
        
        # Verify Hot-water treatment
        hot_water = topics_dict["Hot-water treatment"]
        assert hot_water.corpus_share == 0.15
        assert hot_water.synthetic_share == 0.14
        assert hot_water.real_share == 0.30
        
        # Verify Residue limits
        residue = topics_dict["Residue limits by country"]
        assert residue.corpus_share == 0.35
        assert residue.synthetic_share == 0.38
        assert residue.real_share == 0.25
        
        # Verify Packhouse registration
        packhouse = topics_dict["Packhouse registration"]
        assert packhouse.corpus_share == 0.20
        assert packhouse.synthetic_share == 0.21
        assert packhouse.real_share == 0.10
        
        # Verify Phytosanitary certificate
        phyto = topics_dict["Phytosanitary certificate"]
        assert phyto.corpus_share == 0.10
        assert phyto.synthetic_share == 0.09
        assert phyto.real_share == 0.25
        
        # Verify General background
        general = topics_dict["General background"]
        assert general.corpus_share == 0.20
        assert general.synthetic_share == 0.18
        assert general.real_share == 0.10
    
    def test_has_three_recall_metrics(self):
        """Test that there are exactly 3 recall metric entries."""
        data = get_default_data()
        assert len(data.recall_metrics) == 3
    
    def test_recall_metrics_match_table_105_3(self):
        """Test that recall metrics match Table 105.3 values."""
        data = get_default_data()
        
        # Create a dict for easier lookup
        recall_dict = {r.test_set: r for r in data.recall_metrics}
        
        # Verify All synthetic
        all_synth = recall_dict["All synthetic"]
        assert all_synth.recall_at_5 == 0.91
        assert all_synth.sample_size == 600
        
        # Verify Good synthetic
        good_synth = recall_dict["Good synthetic"]
        assert good_synth.recall_at_5 == 0.80
        assert good_synth.sample_size == 66
        
        # Verify Real questions
        real = recall_dict["Real questions"]
        assert real.recall_at_5 == 0.72
        assert real.sample_size == 40
    
    def test_recall_values_are_realistic(self):
        """Test that recall values are within realistic range (0.72-0.91)."""
        data = get_default_data()
        
        for metric in data.recall_metrics:
            assert 0.72 <= metric.recall_at_5 <= 0.91
            assert 0.0 <= metric.recall_at_5 <= 1.0
    
    def test_config_values_match_case_study(self):
        """Test that configuration values match case study parameters."""
        data = get_default_data()
        
        assert data.synthetic_total == 600
        assert data.audit_sample_size == 120
        assert data.real_question_count == 40
    
    def test_function_has_docstring_with_data_source(self):
        """Test that get_default_data() has a docstring referencing data source."""
        docstring = get_default_data.__doc__
        assert docstring is not None
        assert "Table" in docstring or "case study" in docstring.lower()
    
    def test_default_data_is_valid(self):
        """Test that default data passes all Pydantic validations."""
        # This test will raise an exception if validation fails
        data = get_default_data()
        
        # Verify all required fields are present
        assert data.audit_findings is not None
        assert data.topic_distribution is not None
        assert data.recall_metrics is not None
        assert data.synthetic_total > 0
        assert data.audit_sample_size > 0
        assert data.real_question_count > 0
    
    def test_data_can_be_called_multiple_times(self):
        """Test that get_default_data() can be called multiple times consistently."""
        data1 = get_default_data()
        data2 = get_default_data()
        
        # Both should have same values
        assert len(data1.audit_findings) == len(data2.audit_findings)
        assert len(data1.topic_distribution) == len(data2.topic_distribution)
        assert len(data1.recall_metrics) == len(data2.recall_metrics)


class TestAuditDataValidation:
    """Tests for AuditData model validation."""
    
    def test_valid_audit_data_creates_successfully(self):
        """Test that valid data creates an AuditData instance."""
        data = get_default_data()
        assert isinstance(data, AuditData)
    
    def test_findings_must_sum_to_sample_size(self):
        """Test that audit findings must sum to audit_sample_size."""
        findings = [
            AuditFindings(finding="Good", count=50),
            AuditFindings(finding="Bad", count=50)
        ]
        topics = [
            TopicDistribution(topic="Topic1", corpus_share=1.0, 
                            synthetic_share=1.0, real_share=1.0)
        ]
        recall = [
            RecallMetrics(test_set="Test", recall_at_5=0.9, sample_size=100)
        ]
        
        # This should fail because findings sum to 100 but audit_sample_size is 120
        with pytest.raises(ValueError, match="must sum to audit_sample_size"):
            AuditData(
                audit_findings=findings,
                topic_distribution=topics,
                recall_metrics=recall,
                audit_sample_size=120
            )
    
    def test_topic_shares_must_sum_to_one(self):
        """Test that topic shares must sum to 1.0."""
        findings = [
            AuditFindings(finding="Good", count=60),
            AuditFindings(finding="Bad", count=60)
        ]
        topics = [
            TopicDistribution(topic="Topic1", corpus_share=0.5, 
                            synthetic_share=0.5, real_share=0.5),
            TopicDistribution(topic="Topic2", corpus_share=0.3, 
                            synthetic_share=0.3, real_share=0.3)
        ]
        recall = [
            RecallMetrics(test_set="Test", recall_at_5=0.9, sample_size=100)
        ]
        
        # This should fail because shares sum to 0.8, not 1.0
        with pytest.raises(ValueError, match="must sum to 1.0"):
            AuditData(
                audit_findings=findings,
                topic_distribution=topics,
                recall_metrics=recall,
                audit_sample_size=120
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
