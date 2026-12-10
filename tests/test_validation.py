"""
Tests for CSV/JSON upload validation functions in app/data.py.

This module tests the three validation functions:
- validate_audit_csv
- validate_topic_csv  
- load_uploaded_data
"""

import io
import pytest
from app.data import (
    validate_audit_csv,
    validate_topic_csv,
    load_uploaded_data,
    AuditFindings,
    TopicDistribution,
    AuditData
)


class TestValidateAuditCSV:
    """Tests for validate_audit_csv function."""
    
    def test_valid_audit_csv(self):
        """Test that valid audit CSV is parsed correctly."""
        csv_content = """finding,count
Good questions,66
Lexical leakage,22
Trivial questions,14
Unanswerable/ambiguous,9
Wrong reference answer,9"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        findings, total = validate_audit_csv(file_obj)
        
        assert len(findings) == 5
        assert total == 120
        assert findings[0].finding == "Good questions"
        assert findings[0].count == 66
    
    def test_missing_columns(self):
        """Test that missing required columns are detected."""
        csv_content = """finding
Good questions
Lexical leakage"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "Missing required columns" in str(excinfo.value)
        assert "count" in str(excinfo.value)
    
    def test_invalid_count_non_numeric(self):
        """Test that non-numeric count values are rejected."""
        csv_content = """finding,count
Good questions,abc"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "Invalid 'count' value" in str(excinfo.value)
    
    def test_invalid_count_negative(self):
        """Test that negative count values are rejected."""
        csv_content = """finding,count
Good questions,-5"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "count' must be positive" in str(excinfo.value)
    
    def test_sum_mismatch(self):
        """Test that counts not summing to 120 are rejected."""
        csv_content = """finding,count
Good questions,50
Lexical leakage,30"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "must sum to 120" in str(excinfo.value)
        assert "Current sum: 80" in str(excinfo.value)
    
    def test_empty_csv(self):
        """Test that empty CSV is rejected."""
        csv_content = """finding,count"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "contains no data rows" in str(excinfo.value)
    
    def test_empty_finding_field(self):
        """Test that empty finding field is rejected."""
        csv_content = """finding,count
,66
Lexical leakage,54"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_audit_csv(file_obj)
        
        assert "'finding' field cannot be empty" in str(excinfo.value)


class TestValidateTopicCSV:
    """Tests for validate_topic_csv function."""
    
    def test_valid_topic_csv(self):
        """Test that valid topic CSV is parsed correctly."""
        csv_content = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,0.15,0.14,0.30
Residue limits,0.35,0.38,0.25
Packhouse registration,0.20,0.21,0.10
Phytosanitary certificate,0.10,0.09,0.25
General background,0.20,0.18,0.10"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        topics = validate_topic_csv(file_obj)
        
        assert len(topics) == 5
        assert topics[0].topic == "Hot-water treatment"
        assert topics[0].corpus_share == 0.15
        assert topics[0].synthetic_share == 0.14
        assert topics[0].real_share == 0.30
    
    def test_missing_columns(self):
        """Test that missing required columns are detected."""
        csv_content = """topic,corpus_share
Hot-water treatment,0.15"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_topic_csv(file_obj)
        
        assert "Missing required columns" in str(excinfo.value)
    
    def test_share_out_of_range_high(self):
        """Test that shares > 1 are rejected."""
        csv_content = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,1.5,0.14,0.30"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_topic_csv(file_obj)
        
        assert "must be between 0 and 1" in str(excinfo.value)
        assert "1.5" in str(excinfo.value)
    
    def test_share_out_of_range_negative(self):
        """Test that negative shares are rejected."""
        csv_content = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,0.15,-0.1,0.30"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_topic_csv(file_obj)
        
        assert "must be between 0 and 1" in str(excinfo.value)
    
    def test_non_numeric_share(self):
        """Test that non-numeric share values are rejected."""
        csv_content = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,abc,0.14,0.30"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_topic_csv(file_obj)
        
        assert "Invalid share value" in str(excinfo.value)
    
    def test_empty_topic_field(self):
        """Test that empty topic field is rejected."""
        csv_content = """topic,corpus_share,synthetic_share,real_share
,0.15,0.14,0.30"""
        
        file_obj = io.BytesIO(csv_content.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            validate_topic_csv(file_obj)
        
        assert "'topic' field cannot be empty" in str(excinfo.value)


class TestLoadUploadedData:
    """Tests for load_uploaded_data function."""
    
    def test_valid_all_files(self):
        """Test that valid files produce correct AuditData."""
        audit_csv = """finding,count
Good questions,66
Lexical leakage,22
Trivial questions,14
Unanswerable/ambiguous,9
Wrong reference answer,9"""
        
        topic_csv = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,0.15,0.14,0.30
Residue limits,0.35,0.38,0.25
Packhouse registration,0.20,0.21,0.10
Phytosanitary certificate,0.10,0.09,0.25
General background,0.20,0.18,0.10"""
        
        recall_csv = """test_set,recall_at_5,sample_size
All synthetic,0.91,600
Good synthetic,0.80,66
Real questions,0.72,40"""
        
        audit_file = io.BytesIO(audit_csv.encode('utf-8'))
        topic_file = io.BytesIO(topic_csv.encode('utf-8'))
        recall_file = io.BytesIO(recall_csv.encode('utf-8'))
        
        audit_data = load_uploaded_data(audit_file, topic_file, recall_file)
        
        assert isinstance(audit_data, AuditData)
        assert len(audit_data.audit_findings) == 5
        assert len(audit_data.topic_distribution) == 5
        assert len(audit_data.recall_metrics) == 3
        assert audit_data.audit_sample_size == 120
    
    def test_missing_audit_file(self):
        """Test that missing audit file is detected."""
        with pytest.raises(ValueError) as excinfo:
            load_uploaded_data(None, None, None)
        
        assert "Audit findings file is required" in str(excinfo.value)
    
    def test_missing_topic_file(self):
        """Test that missing topic file is detected."""
        audit_csv = """finding,count
Good questions,120"""
        audit_file = io.BytesIO(audit_csv.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            load_uploaded_data(audit_file, None, None)
        
        assert "Topic distribution file is required" in str(excinfo.value)
    
    def test_invalid_recall_file(self):
        """Test that invalid recall file is handled with clear error."""
        audit_csv = """finding,count
Good questions,66
Lexical leakage,54"""
        
        topic_csv = """topic,corpus_share,synthetic_share,real_share
Hot-water treatment,0.5,0.5,0.5
Other,0.5,0.5,0.5"""
        
        recall_csv = """test_set,recall_at_5
All synthetic,0.91"""
        
        audit_file = io.BytesIO(audit_csv.encode('utf-8'))
        topic_file = io.BytesIO(topic_csv.encode('utf-8'))
        recall_file = io.BytesIO(recall_csv.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            load_uploaded_data(audit_file, topic_file, recall_file)
        
        assert "Recall metrics file" in str(excinfo.value)
        assert "Missing required columns" in str(excinfo.value)
    
    def test_recall_value_out_of_range(self):
        """Test that recall values outside 0-1 are rejected."""
        audit_csv = """finding,count
Good questions,120"""
        
        topic_csv = """topic,corpus_share,synthetic_share,real_share
Topic1,1.0,1.0,1.0"""
        
        recall_csv = """test_set,recall_at_5,sample_size
All synthetic,1.5,600"""
        
        audit_file = io.BytesIO(audit_csv.encode('utf-8'))
        topic_file = io.BytesIO(topic_csv.encode('utf-8'))
        recall_file = io.BytesIO(recall_csv.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            load_uploaded_data(audit_file, topic_file, recall_file)
        
        assert "recall_at_5' must be between 0 and 1" in str(excinfo.value)
    
    def test_recall_negative_sample_size(self):
        """Test that negative sample sizes are rejected."""
        audit_csv = """finding,count
Good questions,120"""
        
        topic_csv = """topic,corpus_share,synthetic_share,real_share
Topic1,1.0,1.0,1.0"""
        
        recall_csv = """test_set,recall_at_5,sample_size
All synthetic,0.91,-10"""
        
        audit_file = io.BytesIO(audit_csv.encode('utf-8'))
        topic_file = io.BytesIO(topic_csv.encode('utf-8'))
        recall_file = io.BytesIO(recall_csv.encode('utf-8'))
        
        with pytest.raises(ValueError) as excinfo:
            load_uploaded_data(audit_file, topic_file, recall_file)
        
        assert "sample_size' must be positive" in str(excinfo.value)
