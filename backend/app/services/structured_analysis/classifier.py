import re
from typing import List, Optional
from app.services.structured_analysis.models import QuestionIntent

# Analytical trigger terms commonly requiring full-table math
STRUCTURED_TRIGGER_PATTERNS = [
    r"\b(average|avg|mean)\b",
    r"\b(total|sum|aggregate)\b",
    r"\b(highest|maximum|max|top|peak)\b",
    r"\b(lowest|minimum|min|bottom)\b",
    r"\b(how many|count|number of)\b",
    r"\b(grouped by|group by|breakdown by|per)\b",
    r"\b(show|list|filter|find)\s+(all\s+)?(customers|rows|items|records|sales|products)\s+(from|where|with|in)\b",
    r"\b(which|who)\s+(has|had|have)\s+(the\s+)?(highest|lowest|most|least)\b",
    r"\b(median|standard deviation|stddev|variance)\b",
]


class IntentClassifier:
    """
    Intelligently routes user queries to Semantic Document RAG vs. Structured Data Analysis.
    """

    @classmethod
    def classify(
        cls,
        question: str,
        available_file_types: Optional[List[str]] = None,
    ) -> QuestionIntent:
        """
        Determines the optimal execution path for a user question.

        Args:
            question: User's question text.
            available_file_types: List of file extensions active in the conversation/workspace.

        Returns:
            QuestionIntent: SEMANTIC_RAG or STRUCTURED_ANALYSIS
        """
        q_lower = question.lower().strip()

        # If no tabular files exist, must use standard RAG
        if available_file_types:
            has_tabular = any(ft.lower().lstrip(".") in ("xlsx", "xls", "csv") for ft in available_file_types)
            if not has_tabular:
                return QuestionIntent.SEMANTIC_RAG

        # Check for structured analytical keywords and query patterns
        matches_structured = any(re.search(pattern, q_lower) for pattern in STRUCTURED_TRIGGER_PATTERNS)

        if matches_structured:
            return QuestionIntent.STRUCTURED_ANALYSIS

        return QuestionIntent.SEMANTIC_RAG
