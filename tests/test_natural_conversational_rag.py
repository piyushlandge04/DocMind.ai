import io
import os
import tempfile
import uuid
import pandas as pd
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.models.document import Document, DocumentStatus, FileType
from app.models.conversation import Conversation, MessageRole
from app.schemas.chat import ChatRequest
from app.services.chat_service import ChatService
from app.services.llm_service import LLMService, LLMGenerationResponse, SourceCitation
from app.services.structured_analysis import (
    AggregationFunction,
    AnalysisOperation,
    IntentClassifier,
    QuestionIntent,
    SafeDataExecutor,
    StructuredAnalysisPlan,
    StructuredDataService,
)


@pytest.fixture
def mock_titanic_csv():
    """Generates a sample Titanic passenger DataFrame for structured data tests."""
    return pd.DataFrame({
        "PassengerId": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "Survived": [0, 1, 1, 1, 0, 0, 0, 0, 1, 1],
        "Pclass": [3, 1, 3, 1, 3, 3, 1, 3, 3, 2],
        "Name": [
            "Braund, Mr. Owen Harris",
            "Cumings, Mrs. John Bradley",
            "Heikkinen, Miss. Laina",
            "Futrelle, Mrs. Jacques Heath",
            "Allen, Mr. William Henry",
            "Moran, Mr. James",
            "McCarthy, Mr. Timothy J",
            "Palsson, Master. Gosta Leonard",
            "Johnson, Mrs. Oscar W",
            "Nasser, Mrs. Nicholas",
        ],
        "Sex": ["male", "female", "female", "female", "male", "male", "male", "male", "female", "female"],
        "Age": [22.0, 38.0, 26.0, 35.0, 35.0, None, 54.0, 2.0, 27.0, 14.0],
        "Fare": [7.25, 71.28, 7.92, 53.10, 8.05, 8.46, 51.86, 21.07, 11.13, 30.07],
        "Embarked": ["S", "C", "S", "S", "S", "Q", "S", "S", "S", "C"],
    })


@pytest.fixture
def mock_customers_csv():
    """Generates a sample Customer Credit Limit DataFrame."""
    return pd.DataFrame({
        "CustomerID": [101, 102, 103, 104, 105],
        "CustomerName": ["ABC Ltd.", "XYZ Corp", "Global Tech", "Apex Industries", "Nexus Ltd."],
        "CreditLimit": [120000.0, 98000.0, 75000.0, 145000.0, 60000.0],
        "Country": ["India", "USA", "UK", "India", "Germany"],
        "Sales": [500000.0, 320000.0, 210000.0, 890000.0, 150000.0],
    })


def test_scenario_1_casual_greeting():
    """Test 1: 'Hi' should classify as GREETING and not force vector retrieval."""
    intent = IntentClassifier.classify("Hi", ["csv"])
    assert intent == QuestionIntent.GREETING

    intent2 = IntentClassifier.classify("Hello there!", ["xlsx", "pdf"])
    assert intent2 == QuestionIntent.GREETING


def test_scenario_2_file_overview():
    """Test 2: 'What is in this file?' should classify as DOCUMENT_OVERVIEW."""
    intent = IntentClassifier.classify("What is in this file?", ["csv"])
    assert intent == QuestionIntent.DOCUMENT_OVERVIEW

    intent2 = IntentClassifier.classify("Summarize this dataset", ["csv"])
    assert intent2 == QuestionIntent.DOCUMENT_OVERVIEW


def test_scenario_3_highest_credit_limit(mock_customers_csv):
    """Test 3: 'Which customer has the highest credit limit?' computes exact max."""
    service = StructuredDataService()
    plan = service.planner.plan_heuristically(
        question="Which customer has the highest credit limit?",
        available_columns=list(mock_customers_csv.columns),
    )
    assert plan.operation == AnalysisOperation.TOP_N
    assert plan.sort_column == "CreditLimit"
    assert plan.sort_ascending is False
    assert plan.limit == 1

    res = SafeDataExecutor.execute_plan(mock_customers_csv, plan, filename="customers.csv")
    assert res.success is True
    assert res.result_data[0]["CustomerName"] == "Apex Industries"
    assert res.result_data[0]["CreditLimit"] == 145000.0


def test_scenario_4_average_sales(mock_customers_csv):
    """Test 4: 'What is the average sales?' calculates exact mathematical mean."""
    service = StructuredDataService()
    plan = service.planner.plan_heuristically(
        question="What is the average sales?",
        available_columns=list(mock_customers_csv.columns),
    )
    assert plan.operation == AnalysisOperation.AGGREGATION
    assert plan.aggregation_func == AggregationFunction.MEAN
    assert plan.target_column == "Sales"

    res = SafeDataExecutor.execute_plan(mock_customers_csv, plan, filename="customers.csv")
    assert res.success is True
    # (500000 + 320000 + 210000 + 890000 + 150000) / 5 = 414000.0
    assert res.result_data["value"] == 414000.0


def test_scenario_5_top_5_followup(mock_customers_csv):
    """Test 5: 'Show me the top 5' parses limit=5 with context."""
    service = StructuredDataService()
    history = [
        {"role": "user", "content": "Who has the highest credit limit?"},
        {"role": "assistant", "content": "Apex Industries has the highest credit limit of $145,000."},
    ]
    plan = service.planner.plan_heuristically(
        question="Show me the top 5",
        available_columns=list(mock_customers_csv.columns),
        conversation_history=history,
    )
    assert plan.operation == AnalysisOperation.TOP_N
    assert plan.limit == 5
    assert plan.sort_column == "CreditLimit"


def test_scenario_6_second_highest_credit_limit(mock_customers_csv):
    """Test 6: 'Who is the second highest?' computes offset 1 (2nd rank)."""
    service = StructuredDataService()
    history = [
        {"role": "user", "content": "Which customer has the highest credit limit?"},
        {"role": "assistant", "content": "Apex Industries has the highest credit limit of $145,000."},
    ]
    plan = service.planner.plan_heuristically(
        question="What about the second highest?",
        available_columns=list(mock_customers_csv.columns),
        conversation_history=history,
    )
    assert plan.operation == AnalysisOperation.TOP_N
    assert plan.offset == 1
    assert plan.limit == 1
    assert plan.sort_column == "CreditLimit"

    res = SafeDataExecutor.execute_plan(mock_customers_csv, plan, filename="customers.csv")
    assert res.success is True
    # Highest is Apex (145000), 2nd highest is ABC Ltd. (120000)
    assert res.result_data[0]["CustomerName"] == "ABC Ltd."
    assert res.result_data[0]["CreditLimit"] == 120000.0


def test_scenario_8_general_knowledge_rag_definition():
    """Test 8: 'What is RAG?' classifies as GENERAL_KNOWLEDGE without forcing document RAG."""
    intent = IntentClassifier.classify("What is RAG?", ["pdf", "csv"])
    assert intent == QuestionIntent.GENERAL_KNOWLEDGE

    intent2 = IntentClassifier.classify("Explain RAG", ["csv"])
    assert intent2 == QuestionIntent.GENERAL_KNOWLEDGE


def test_scenario_9_filter_by_condition(mock_customers_csv):
    """Test 9: 'Show customers whose credit limit is above 100000' filters rows."""
    service = StructuredDataService()
    plan = service.planner.plan_heuristically(
        question="Show customers whose credit limit is above 100000",
        available_columns=list(mock_customers_csv.columns),
    )
    assert plan.operation == AnalysisOperation.FILTER_AND_DISPLAY
    assert len(plan.filters) == 1
    assert plan.filters[0].column == "CreditLimit"
    assert plan.filters[0].value == 100000.0

    res = SafeDataExecutor.execute_plan(mock_customers_csv, plan, filename="customers.csv")
    assert res.success is True
    assert res.row_count == 2
    names = [r["CustomerName"] for r in res.result_data]
    assert "ABC Ltd." in names
    assert "Apex Industries" in names


def test_scenario_10_average_age_titanic(mock_titanic_csv):
    """Test 10: 'What is the average age?' calculates mean from numeric column."""
    service = StructuredDataService()
    plan = service.planner.plan_heuristically(
        question="What is the average age?",
        available_columns=list(mock_titanic_csv.columns),
    )
    assert plan.operation == AnalysisOperation.AGGREGATION
    assert plan.aggregation_func == AggregationFunction.MEAN
    assert plan.target_column == "Age"

    res = SafeDataExecutor.execute_plan(mock_titanic_csv, plan, filename="train.csv")
    assert res.success is True
    # Non-null ages: [22, 38, 26, 35, 35, 54, 2, 27, 14] sum=253 / 9 = 28.111...
    assert round(res.result_data["value"], 2) == 28.11
