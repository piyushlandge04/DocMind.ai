import enum
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field


class QuestionIntent(str, enum.Enum):
    """Classification of query intent."""
    GREETING = "greeting"                       # Casual greetings (e.g. "Hi", "Hello")
    GENERAL_KNOWLEDGE = "general_knowledge"     # General domain questions (e.g. "What is RAG?")
    DOCUMENT_OVERVIEW = "document_overview"     # File summaries & schemas (e.g. "What is in this file?")
    STRUCTURED_ANALYSIS = "structured_analysis" # Quantitative/tabular calculations (e.g. "What is average sales?")
    SEMANTIC_RAG = "semantic_rag"               # Qualitative document search (e.g. "Key skills in resume")
    HYBRID = "hybrid"                           # Mixed questions


class ComparisonOp(str, enum.Enum):
    """Allowed comparison operators for DataFrame filtering."""
    EQUALS = "eq"
    NOT_EQUALS = "neq"
    GREATER_THAN = "gt"
    GREATER_EQUAL = "gte"
    LESS_THAN = "lt"
    LESS_EQUAL = "lte"
    CONTAINS = "contains"
    STARTS_WITH = "starts_with"
    IN = "in"


class AggregationFunction(str, enum.Enum):
    """Allowed deterministic aggregation functions."""
    SUM = "sum"
    MEAN = "mean"
    COUNT = "count"
    MIN = "min"
    MAX = "max"
    MEDIAN = "median"
    UNIQUE_COUNT = "nunique"
    DESCRIBE = "describe"


class AnalysisOperation(str, enum.Enum):
    """Controlled analytical operations."""
    AGGREGATION = "aggregation"           # e.g., sum(sales), mean(salary)
    FILTER_AND_DISPLAY = "filter_display" # e.g., show customers where country == 'India'
    TOP_N = "top_n"                       # e.g., customer with highest credit limit
    GROUP_BY = "group_by"                 # e.g., total sales grouped by region
    SUMMARY = "summary"                   # e.g., dataset overview


class FilterClause(BaseModel):
    """Single column filter condition."""
    column: str = Field(description="Exact column name")
    operator: ComparisonOp = Field(default=ComparisonOp.EQUALS, description="Comparison operator")
    value: Any = Field(description="Target value to compare against")


class StructuredAnalysisPlan(BaseModel):
    """
    Declarative query specification executed by the secure Pandas engine.
    Zero Python code execution; purely structured operations.
    """
    operation: AnalysisOperation
    target_sheet: Optional[str] = None
    filters: List[FilterClause] = Field(default_factory=list)
    aggregation_func: Optional[AggregationFunction] = None
    target_column: Optional[str] = None
    group_by_column: Optional[str] = None
    sort_column: Optional[str] = None
    entity_column: Optional[str] = None
    sort_ascending: bool = False
    offset: int = 0
    limit: int = Field(default=10, ge=1, le=100)

    model_config = ConfigDict(from_attributes=True)


class StructuredAnalysisResult(BaseModel):
    """Result of safe tabular data execution."""
    success: bool
    operation: str
    result_data: Any
    formatted_summary: str
    row_count: int
    source_filename: str
    source_sheet: Optional[str] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
