import re
from typing import List, Optional
from app.services.structured_analysis.models import QuestionIntent

GREETING_PATTERNS = [
    r"^(hi|hello|hey|greetings|good\s+(morning|afternoon|evening)|howdy|sup|hola)(\s+.*|\!|\.|\?)?$",
    r"^(hey\s+there|hello\s+there|hi\s+there)(\!|\.|\?)?$",
]

GENERAL_KNOWLEDGE_PATTERNS = [
    r"^(what\s+is\s+rag|explain\s+rag|what\s+does\s+rag\s+mean|what\s+is\s+retrieval\s+augmented\s+generation)(\?|\.)?$",
    r"^(what\s+can\s+you\s+do|how\s+can\s+you\s+help|what\s+are\s+your\s+capabilities|how\s+do\s+you\s+work|who\s+are\s+you|help)(\?|\.)?$",
    r"^(explain\s+(embeddings|vectors|vector\s+database|qdrant|fastapi|machine\s+learning|deep\s+learning|llm))(\?|\.)?$",
]

OVERVIEW_PATTERNS = [
    r"(what('s|\s+is)\s+(in|inside)\s+(this|the)\s+(file|document|dataset|data|csv|sheet|table|workbook|pdf))",
    r"^(what('s|\s+is)\s+(this|the)\s+(file|document|dataset|data|pdf)\??)$",
    r"^(what\s+is\s+in\s+this\??)$",
    r"^(what('s|\s+is)\s+this\??)$",
    r"^((summarize|summarise|explain|describe|overview\s+of|tell\s+me\s+about)\s+(this|the)\s+(file|document|dataset|data|pdf|spreadsheet|presentation|report)(\s+for\s+me)?\??)$",
    r"^(give\s+(me\s+)?(an?\s+)?(overview|summary)\s+(of\s+)?(this|the)\s+(file|document|dataset|data|pdf)\??)$",
    r"^(what\s+columns(\s+are\s+(there|in\s+this\s+file))?\??)",
    r"^(show\s+columns|list\s+columns|column\s+names)",
]

STRUCTURED_TRIGGER_PATTERNS = [
    r"\b(average|avg|mean)\b",
    r"\b(total|sum|aggregate)\b",
    r"\b(highest|maximum|max|top|peak|greatest)\b",
    r"\b(lowest|minimum|min|bottom|least|smallest)\b",
    r"\b(how many|count|number of|percentage|proportion|ratio|fraction|share)\b",
    r"\b(second|2nd|third|3rd|fourth|4th|fifth|5th)\s+(highest|lowest|most|least|best|worst|top|bottom)\b",
    r"\b(sort|order by|ranked by|grouped by|group by|breakdown by|per)\b",
    r"\b(show|list|filter|find|give me)\s+(the\s+)?(all\s+)?(top|bottom\s+)?\d*\s*(customers|rows|items|records|sales|products|passengers|users|entries|people)\b",
    r"\b(which|who)\s+(has|had|have|is|was|got|paid|earned)\s+(the\s+)?(highest|lowest|most|least|second|top|maximum|minimum)\b",
    r"\b(above|below|greater than|less than|more than|exceeding|under|equal to)\s+[\$0-9]+",
    r"\b(credit limit|buy price|fare|age|survived|survival rate|salary|revenue|price|cost|sales)\b",
    r"\bwhat is the\s+(credit limit|fare|age|salary|price|revenue|sales)\s+of\b",
    r"\b(what about the second|show me the top|how about the)\b",
    r"\b(median|standard deviation|stddev|variance)\b",
]


class IntentClassifier:
    """
    Intelligently routes user queries to appropriate execution pipelines.
    """

    @classmethod
    def classify(
        cls,
        question: str,
        available_file_types: Optional[List[str]] = None,
    ) -> QuestionIntent:
        q_clean = question.strip()
        q_lower = q_clean.lower()

        # 1. Check Greetings
        if any(re.match(pattern, q_lower) for pattern in GREETING_PATTERNS):
            return QuestionIntent.GREETING

        # 2. Check General Knowledge
        if any(re.match(pattern, q_lower) for pattern in GENERAL_KNOWLEDGE_PATTERNS):
            return QuestionIntent.GENERAL_KNOWLEDGE

        # 3. Check File/Dataset Overview
        if any(re.search(pattern, q_lower) for pattern in OVERVIEW_PATTERNS):
            return QuestionIntent.DOCUMENT_OVERVIEW

        # 4. Check Structured Tabular Analysis
        if available_file_types:
            has_tabular = any(ft.lower().lstrip(".") in ("xlsx", "xls", "csv") for ft in available_file_types)
            if has_tabular:
                if any(re.search(pattern, q_lower) for pattern in STRUCTURED_TRIGGER_PATTERNS):
                    return QuestionIntent.STRUCTURED_ANALYSIS

        # 5. Default to Semantic Document RAG
        return QuestionIntent.SEMANTIC_RAG

