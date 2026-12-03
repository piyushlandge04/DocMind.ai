import os
import tempfile
import numpy as np
import pandas as pd
import pytest
from app.services.structured_analysis import (
    AggregationFunction,
    AnalysisOperation,
    ComparisonOp,
    FilterClause,
    IntentClassifier,
    QuestionIntent,
    SafeDataExecutor,
    StructuredAnalysisPlan,
    StructuredDataService,
)


def test_intent_classification():
    """Verify natural language questions are correctly routed to Structured Analysis or Semantic RAG."""
    # Structured queries with tabular files present
    assert (
        IntentClassifier.classify("What is the average sales?", ["xlsx"])
        == QuestionIntent.STRUCTURED_ANALYSIS
    )
    assert (
        IntentClassifier.classify("Which customer has the highest credit limit?", ["csv"])
        == QuestionIntent.STRUCTURED_ANALYSIS
    )
    assert (
        IntentClassifier.classify("Show customers from India.", ["xlsx"])
        == QuestionIntent.STRUCTURED_ANALYSIS
    )
    assert (
        IntentClassifier.classify("What was the total revenue in 2025?", ["csv"])
        == QuestionIntent.STRUCTURED_ANALYSIS
    )

    # Qualitative semantic questions should route to RAG
    assert (
        IntentClassifier.classify("Summarize the company NDA and privacy policy.", ["pdf", "xlsx"])
        == QuestionIntent.SEMANTIC_RAG
    )
    assert (
        IntentClassifier.classify("How does vector indexing work?", ["docx"])
        == QuestionIntent.SEMANTIC_RAG
    )


def test_safe_executor_average_aggregation():
    """Test safe average calculation across all rows."""
    df = pd.DataFrame({
        "Product": ["A", "B", "C", "D"],
        "Sales": [100, 200, 300, 400],
    })

    plan = StructuredAnalysisPlan(
        operation=AnalysisOperation.AGGREGATION,
        aggregation_func=AggregationFunction.MEAN,
        target_column="Sales",
    )

    res = SafeDataExecutor.execute_plan(df, plan, filename="test.csv")
    assert res.success is True
    assert res.result_data["value"] == 250.0
    assert "Average (Mean) of 'Sales': 250.00" in res.formatted_summary


def test_safe_executor_top_n_highest():
    """Test safe Top-N highest row retrieval."""
    df = pd.DataFrame({
        "Customer": ["Acme Corp", "Beta LLC", "Gamma Inc"],
        "Credit_Limit": [50000, 150000, 80000],
    })

    plan = StructuredAnalysisPlan(
        operation=AnalysisOperation.TOP_N,
        sort_column="Credit_Limit",
        sort_ascending=False,
        limit=1,
    )

    res = SafeDataExecutor.execute_plan(df, plan, filename="customers.xlsx")
    assert res.success is True
    assert len(res.result_data) == 1
    assert res.result_data[0]["Customer"] == "Beta LLC"
    assert res.result_data[0]["Credit_Limit"] == 150000


def test_safe_executor_filter_and_display():
    """Test safe column equality filtering."""
    df = pd.DataFrame({
        "Customer": ["Piyush", "John", "Rahul", "Emma"],
        "Country": ["India", "USA", "India", "UK"],
        "Plan": ["Enterprise", "Basic", "Pro", "Free"],
    })

    plan = StructuredAnalysisPlan(
        operation=AnalysisOperation.FILTER_AND_DISPLAY,
        filters=[FilterClause(column="Country", operator=ComparisonOp.EQUALS, value="India")],
        limit=10,
    )

    res = SafeDataExecutor.execute_plan(df, plan, filename="users.csv")
    assert res.success is True
    assert res.row_count == 2
    assert len(res.result_data) == 2
    customers = [r["Customer"] for r in res.result_data]
    assert "Piyush" in customers
    assert "Rahul" in customers


@pytest.mark.anyio
async def test_structured_data_service_end_to_end():
    """Test full file loading, heuristic planning, and execution via StructuredDataService."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "financials.csv")
        df = pd.DataFrame({
            "Year": [2024, 2025, 2025, 2026],
            "Revenue": [1000000, 1200000, 800000, 1500000],
        })
        df.to_csv(csv_path, index=False)

        service = StructuredDataService()
        result = await service.analyze_file(
            storage_path=csv_path,
            filename="financials.csv",
            question="What was the total revenue in 2025?",
        )

        assert result.success is True
        # Total revenue for 2025 should be 1,200,000 + 800,000 = 2,000,000
        assert result.result_data["value"] == 2000000.0
        assert "Total Sum of 'Revenue': 2,000,000.00" in result.formatted_summary


@pytest.mark.anyio
async def test_multi_column_numeric_preference_xlsx_and_csv():
    """Verify planner picks numeric metric column over subject/entity text column when both appear in the question."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "budgets.csv")
        pd.DataFrame({
            "Department": ["AI Research", "Cloud Infra", "Security"],
            "AnnualBudget": [450000, 620000, 310000],
        }).to_csv(csv_path, index=False)

        service = StructuredDataService()
        res = await service.analyze_file(
            storage_path=csv_path,
            filename="budgets.csv",
            question="Which department has the highest AnnualBudget?",
        )
        assert res.success is True
        assert res.result_data[0]["Department"] == "Cloud Infra"
        assert res.result_data[0]["AnnualBudget"] == 620000
