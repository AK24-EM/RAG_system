"""
Data models and validation layer for Mango RAG Test-Set Auditor.

This module defines Pydantic models for data validation and provides
default hardcoded data matching the case study from Tables 105.1-105.3.
"""

import csv
import io
import json
from typing import List, Tuple, Optional, BinaryIO
from pydantic import BaseModel, Field, field_validator, model_validator


class AuditFindings(BaseModel):
    """
    Represents the breakdown of audit findings from manual review of synthetic questions.
    
    Each field represents a category from the quality audit. The sum of all counts
    must equal the audit sample size.
    
    Attributes:
        finding: The name of the finding category
        count: The number of questions in this category (must be positive)
    """
    finding: str
    count: int = Field(gt=0, description="Number of questions in this category")
    
    @field_validator('count')
    @classmethod
    def validate_positive_count(cls, v: int) -> int:
        """Validate that count is positive."""
        if v <= 0:
            raise ValueError(f"Count must be positive, got {v}")
        return v


class TopicDistribution(BaseModel):
    """
    Represents topic coverage distribution across corpus, synthetic, and real questions.
    
    Each topic has three distribution shares that must be between 0 and 1 (representing
    percentages as decimals).
    
    Attributes:
        topic: The name of the topic
        corpus_share: Proportion of corpus devoted to this topic (0-1)
        synthetic_share: Proportion of synthetic questions about this topic (0-1)
        real_share: Proportion of real user questions about this topic (0-1)
    """
    topic: str
    corpus_share: float = Field(ge=0, le=1, description="Corpus proportion for this topic")
    synthetic_share: float = Field(ge=0, le=1, description="Synthetic proportion for this topic")
    real_share: float = Field(ge=0, le=1, description="Real user proportion for this topic")
    
    @field_validator('corpus_share', 'synthetic_share', 'real_share')
    @classmethod
    def validate_share_range(cls, v: float) -> float:
        """Validate that shares are between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError(f"Share must be between 0 and 1, got {v}")
        return v


class RecallMetrics(BaseModel):
    """
    Represents Recall@5 metrics for different test sets.
    
    Each metric represents the proportion of questions where the correct chunk
    appears in the top 5 retrieval results.
    
    Attributes:
        test_set: Name of the test set
        recall_at_5: Recall@5 score (0-1)
        sample_size: Number of questions in this test set
    """
    test_set: str
    recall_at_5: float = Field(ge=0, le=1, description="Recall@5 score")
    sample_size: int = Field(gt=0, description="Number of questions in test set")
    
    @field_validator('recall_at_5')
    @classmethod
    def validate_recall_range(cls, v: float) -> float:
        """Validate that recall is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError(f"Recall must be between 0 and 1, got {v}")
        return v


class AuditData(BaseModel):
    """
    Top-level container for all audit data.
    
    This model aggregates audit findings, topic distributions, and recall metrics,
    along with configuration settings for the audit.
    
    Attributes:
        audit_findings: List of audit finding categories with counts
        topic_distribution: List of topics with their distribution shares
        recall_metrics: List of recall measurements for different test sets
        synthetic_total: Total number of synthetic questions generated
        audit_sample_size: Number of questions manually audited
        real_question_count: Number of real user questions collected
    """
    audit_findings: List[AuditFindings]
    topic_distribution: List[TopicDistribution]
    recall_metrics: List[RecallMetrics]
    synthetic_total: int = Field(default=600, gt=0)
    audit_sample_size: int = Field(default=120, gt=0)
    real_question_count: int = Field(default=40, gt=0)
    
    @model_validator(mode='after')
    def validate_findings_sum(self):
        """Validate that audit findings sum to audit_sample_size."""
        total_count = sum(finding.count for finding in self.audit_findings)
        if total_count != self.audit_sample_size:
            raise ValueError(
                f"Audit findings must sum to audit_sample_size. "
                f"Expected {self.audit_sample_size}, got {total_count}"
            )
        return self
    
    @model_validator(mode='after')
    def validate_topic_shares_sum(self):
        """Validate that topic shares sum to approximately 1.0 (within tolerance)."""
        tolerance = 0.01
        
        corpus_sum = sum(topic.corpus_share for topic in self.topic_distribution)
        if abs(corpus_sum - 1.0) > tolerance:
            raise ValueError(
                f"Corpus shares must sum to 1.0 (±{tolerance}). Got {corpus_sum:.3f}"
            )
        
        synthetic_sum = sum(topic.synthetic_share for topic in self.topic_distribution)
        if abs(synthetic_sum - 1.0) > tolerance:
            raise ValueError(
                f"Synthetic shares must sum to 1.0 (±{tolerance}). Got {synthetic_sum:.3f}"
            )
        
        real_sum = sum(topic.real_share for topic in self.topic_distribution)
        if abs(real_sum - 1.0) > tolerance:
            raise ValueError(
                f"Real shares must sum to 1.0 (±{tolerance}). Got {real_sum:.3f}"
            )
        
        return self


# Default hardcoded data from Tables 105.1, 105.2, and 105.3
# This data represents the case study for the Ratnagiri Mango Export Board

# Table 105.1: Audit findings from manual review of 120 synthetic questions
DEFAULT_FINDINGS = [
    {"finding": "Good questions", "count": 66},
    {"finding": "Lexical leakage", "count": 22},
    {"finding": "Trivial questions", "count": 14},
    {"finding": "Unanswerable/ambiguous", "count": 9},
    {"finding": "Wrong reference answer", "count": 9}
]

# Table 105.2: Topic distribution across corpus, synthetic, and real questions
DEFAULT_TOPICS = [
    {
        "topic": "Hot-water treatment",
        "corpus_share": 0.15,
        "synthetic_share": 0.14,
        "real_share": 0.30
    },
    {
        "topic": "Residue limits by country",
        "corpus_share": 0.35,
        "synthetic_share": 0.38,
        "real_share": 0.25
    },
    {
        "topic": "Packhouse registration",
        "corpus_share": 0.20,
        "synthetic_share": 0.21,
        "real_share": 0.10
    },
    {
        "topic": "Phytosanitary certificate",
        "corpus_share": 0.10,
        "synthetic_share": 0.09,
        "real_share": 0.25
    },
    {
        "topic": "General background",
        "corpus_share": 0.20,
        "synthetic_share": 0.18,
        "real_share": 0.10
    }
]

# Table 105.3: Recall@5 metrics for different test sets
DEFAULT_RECALL = [
    {"test_set": "All synthetic", "recall_at_5": 0.91, "sample_size": 600},
    {"test_set": "Good synthetic", "recall_at_5": 0.80, "sample_size": 66},
    {"test_set": "Real questions", "recall_at_5": 0.72, "sample_size": 40}
]


def get_default_data() -> AuditData:
    """
    Load default hardcoded data from the case study.
    
    This function returns an AuditData instance populated with data from
    Tables 105.1, 105.2, and 105.3 from the Ratnagiri Mango Export Board
    case study. The data represents:
    
    - 120 synthetic questions manually audited across 5 finding categories
    - 5 topics with corpus, synthetic, and real question distributions
    - Recall@5 metrics for all synthetic (n=600), good synthetic (n=66), 
      and real questions (n=40)
    
    Returns:
        AuditData: Validated instance containing all default data
    
    Data Source:
        Tables 105.1-105.3 from the Mango RAG Test-Set Auditor case study
        
    Example:
        >>> data = get_default_data()
        >>> sum(f.count for f in data.audit_findings)
        120
        >>> data.recall_metrics[0].recall_at_5
        0.91
    """
    # Convert dictionaries to Pydantic model instances
    findings = [AuditFindings(**f) for f in DEFAULT_FINDINGS]
    topics = [TopicDistribution(**t) for t in DEFAULT_TOPICS]
    recall = [RecallMetrics(**r) for r in DEFAULT_RECALL]
    
    # Create and return validated AuditData instance
    return AuditData(
        audit_findings=findings,
        topic_distribution=topics,
        recall_metrics=recall,
        synthetic_total=600,
        audit_sample_size=120,
        real_question_count=40
    )


def validate_audit_csv(file_content: BinaryIO) -> Tuple[List[AuditFindings], int]:
    """
    Validates audit findings CSV file and returns parsed data.
    
    Expected CSV format:
    ```
    finding,count
    Good questions,66
    Lexical leakage,22
    Trivial questions,14
    Unanswerable/ambiguous,9
    Wrong reference answer,9
    ```
    
    Args:
        file_content: File-like object containing CSV data
        
    Returns:
        Tuple of (List[AuditFindings], total_count)
        
    Raises:
        ValueError: If CSV is malformed, missing required columns, 
                   contains invalid values, or sum doesn't equal 120
    """
    try:
        # Read CSV content
        content = file_content.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8')
        
        csv_reader = csv.DictReader(io.StringIO(content))
        
        # Check required columns
        if csv_reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header row")
        
        required_columns = {'finding', 'count'}
        actual_columns = set(csv_reader.fieldnames)
        missing_columns = required_columns - actual_columns
        
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {', '.join(sorted(missing_columns))}. "
                f"Expected columns: 'finding', 'count'"
            )
        
        # Parse rows
        findings = []
        total_count = 0
        row_number = 1  # Start from 1 (header is row 0)
        
        for row in csv_reader:
            row_number += 1
            
            # Validate finding name
            finding_name = row['finding'].strip()
            if not finding_name:
                raise ValueError(f"Row {row_number}: 'finding' field cannot be empty")
            
            # Validate count
            try:
                count_value = int(row['count'])
            except (ValueError, KeyError) as e:
                raise ValueError(
                    f"Row {row_number}: Invalid 'count' value '{row.get('count', 'MISSING')}'. "
                    f"Must be a positive integer"
                )
            
            if count_value <= 0:
                raise ValueError(
                    f"Row {row_number}: 'count' must be positive, got {count_value}"
                )
            
            findings.append(AuditFindings(finding=finding_name, count=count_value))
            total_count += count_value
        
        # Check if we have any data
        if not findings:
            raise ValueError("CSV file contains no data rows")
        
        # Validate sum equals 120
        expected_sum = 120
        if total_count != expected_sum:
            raise ValueError(
                f"Audit findings must sum to {expected_sum}. "
                f"Current sum: {total_count}. "
                f"Please check your counts."
            )
        
        return findings, total_count
        
    except csv.Error as e:
        raise ValueError(f"CSV parsing error: {str(e)}")
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Unexpected error reading CSV: {str(e)}")


def validate_topic_csv(file_content: BinaryIO) -> List[TopicDistribution]:
    """
    Validates topic distribution CSV file and returns parsed data.
    
    Expected CSV format:
    ```
    topic,corpus_share,synthetic_share,real_share
    Hot-water treatment,0.15,0.14,0.30
    Residue limits,0.35,0.38,0.25
    Packhouse registration,0.20,0.21,0.10
    Phytosanitary certificate,0.10,0.09,0.25
    General background,0.20,0.18,0.10
    ```
    
    Args:
        file_content: File-like object containing CSV data
        
    Returns:
        List[TopicDistribution]
        
    Raises:
        ValueError: If CSV is malformed, missing required columns,
                   contains invalid values, or shares are not in range 0-1
    """
    try:
        # Read CSV content
        content = file_content.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8')
        
        csv_reader = csv.DictReader(io.StringIO(content))
        
        # Check required columns
        if csv_reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header row")
        
        required_columns = {'topic', 'corpus_share', 'synthetic_share', 'real_share'}
        actual_columns = set(csv_reader.fieldnames)
        missing_columns = required_columns - actual_columns
        
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {', '.join(sorted(missing_columns))}. "
                f"Expected columns: 'topic', 'corpus_share', 'synthetic_share', 'real_share'"
            )
        
        # Parse rows
        topics = []
        row_number = 1  # Start from 1 (header is row 0)
        
        for row in csv_reader:
            row_number += 1
            
            # Validate topic name
            topic_name = row['topic'].strip()
            if not topic_name:
                raise ValueError(f"Row {row_number}: 'topic' field cannot be empty")
            
            # Validate shares
            try:
                corpus_share = float(row['corpus_share'])
                synthetic_share = float(row['synthetic_share'])
                real_share = float(row['real_share'])
            except (ValueError, KeyError) as e:
                raise ValueError(
                    f"Row {row_number}: Invalid share value. "
                    f"All shares must be numeric values between 0 and 1"
                )
            
            # Check range 0-1 for each share
            shares = {
                'corpus_share': corpus_share,
                'synthetic_share': synthetic_share,
                'real_share': real_share
            }
            
            for share_name, share_value in shares.items():
                if not (0 <= share_value <= 1):
                    raise ValueError(
                        f"Row {row_number}: '{share_name}' must be between 0 and 1, "
                        f"got {share_value}"
                    )
            
            topics.append(TopicDistribution(
                topic=topic_name,
                corpus_share=corpus_share,
                synthetic_share=synthetic_share,
                real_share=real_share
            ))
        
        # Check if we have any data
        if not topics:
            raise ValueError("CSV file contains no data rows")
        
        return topics
        
    except csv.Error as e:
        raise ValueError(f"CSV parsing error: {str(e)}")
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Unexpected error reading CSV: {str(e)}")


def load_uploaded_data(
    audit_file: Optional[BinaryIO],
    topic_file: Optional[BinaryIO],
    recall_file: Optional[BinaryIO]
) -> AuditData:
    """
    Loads and validates uploaded data files, returning a complete AuditData object.
    
    This function integrates all validation steps and constructs a validated
    AuditData instance from uploaded CSV files.
    
    Expected file formats:
    
    **audit_file** (audit findings CSV):
    ```
    finding,count
    Good questions,66
    Lexical leakage,22
    ...
    ```
    
    **topic_file** (topic distribution CSV):
    ```
    topic,corpus_share,synthetic_share,real_share
    Hot-water treatment,0.15,0.14,0.30
    ...
    ```
    
    **recall_file** (recall metrics CSV):
    ```
    test_set,recall_at_5,sample_size
    All synthetic,0.91,600
    Good synthetic,0.80,66
    Real questions,0.72,40
    ```
    
    Args:
        audit_file: File containing audit findings (required)
        topic_file: File containing topic distributions (required)
        recall_file: File containing recall metrics (required)
        
    Returns:
        AuditData: Validated data object ready for use in dashboard
        
    Raises:
        ValueError: If any file is missing, malformed, or contains invalid data
    """
    # Check required files
    if audit_file is None:
        raise ValueError("Audit findings file is required")
    if topic_file is None:
        raise ValueError("Topic distribution file is required")
    if recall_file is None:
        raise ValueError("Recall metrics file is required")
    
    # Validate audit findings
    try:
        audit_findings, audit_sum = validate_audit_csv(audit_file)
    except ValueError as e:
        raise ValueError(f"Audit findings file error: {str(e)}")
    
    # Validate topic distribution
    try:
        topic_distribution = validate_topic_csv(topic_file)
    except ValueError as e:
        raise ValueError(f"Topic distribution file error: {str(e)}")
    
    # Validate recall metrics
    try:
        content = recall_file.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8')
        
        csv_reader = csv.DictReader(io.StringIO(content))
        
        if csv_reader.fieldnames is None:
            raise ValueError("Recall metrics file: CSV file is empty or has no header row")
        
        required_columns = {'test_set', 'recall_at_5', 'sample_size'}
        actual_columns = set(csv_reader.fieldnames)
        missing_columns = required_columns - actual_columns
        
        if missing_columns:
            raise ValueError(
                f"Recall metrics file: Missing required columns: {', '.join(sorted(missing_columns))}. "
                f"Expected columns: 'test_set', 'recall_at_5', 'sample_size'"
            )
        
        recall_metrics = []
        row_number = 1
        
        for row in csv_reader:
            row_number += 1
            
            test_set_name = row['test_set'].strip()
            if not test_set_name:
                raise ValueError(f"Recall metrics file row {row_number}: 'test_set' field cannot be empty")
            
            try:
                recall_value = float(row['recall_at_5'])
                sample_size = int(row['sample_size'])
            except (ValueError, KeyError):
                raise ValueError(
                    f"Recall metrics file row {row_number}: Invalid numeric values. "
                    f"'recall_at_5' must be a number between 0 and 1, "
                    f"'sample_size' must be a positive integer"
                )
            
            if not (0 <= recall_value <= 1):
                raise ValueError(
                    f"Recall metrics file row {row_number}: 'recall_at_5' must be between 0 and 1, "
                    f"got {recall_value}"
                )
            
            if sample_size <= 0:
                raise ValueError(
                    f"Recall metrics file row {row_number}: 'sample_size' must be positive, "
                    f"got {sample_size}"
                )
            
            recall_metrics.append(RecallMetrics(
                test_set=test_set_name,
                recall_at_5=recall_value,
                sample_size=sample_size
            ))
        
        if not recall_metrics:
            raise ValueError("Recall metrics file: CSV contains no data rows")
        
    except csv.Error as e:
        raise ValueError(f"Recall metrics file: CSV parsing error: {str(e)}")
    except ValueError as e:
        if "Recall metrics file" in str(e):
            raise
        raise ValueError(f"Recall metrics file error: {str(e)}")
    
    # Create and validate complete AuditData object
    try:
        audit_data = AuditData(
            audit_findings=audit_findings,
            topic_distribution=topic_distribution,
            recall_metrics=recall_metrics,
            synthetic_total=600,  # Default value
            audit_sample_size=audit_sum,
            real_question_count=40  # Default value
        )
        return audit_data
    except ValueError as e:
        raise ValueError(f"Data validation error: {str(e)}")


# Example usage demonstrating valid data instantiation
if __name__ == "__main__":
    # Load default data using the new function
    audit_data = get_default_data()
    
    print("✓ AuditData instance created successfully from default data!")
    print(f"  Total findings: {sum(f.count for f in audit_data.audit_findings)}")
    print(f"  Corpus shares sum: {sum(t.corpus_share for t in audit_data.topic_distribution):.2f}")
    print(f"  Synthetic shares sum: {sum(t.synthetic_share for t in audit_data.topic_distribution):.2f}")
    print(f"  Real shares sum: {sum(t.real_share for t in audit_data.topic_distribution):.2f}")
    print(f"  Number of topics: {len(audit_data.topic_distribution)}")
    print(f"  Number of recall metrics: {len(audit_data.recall_metrics)}")
    print(f"\nRecall metrics:")
    for metric in audit_data.recall_metrics:
        print(f"  {metric.test_set}: {metric.recall_at_5:.2f} (n={metric.sample_size})")
