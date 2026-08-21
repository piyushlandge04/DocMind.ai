import json
import logging
import re
from typing import Any, Dict, List, Optional
from openai import AsyncOpenAI
from app.config.settings import settings
from app.services.structured_analysis.models import (
    AggregationFunction,
    AnalysisOperation,
    ComparisonOp,
    FilterClause,
    StructuredAnalysisPlan,
)

logger = logging.getLogger("rag_chatbot.structured_analysis.planner")


class QueryPlanner:
    """
    Translates natural language questions into safe, declarative StructuredAnalysisPlan instances.
    Uses heuristic extraction or OpenAI structured JSON extraction.
    """

    @classmethod
    def plan_heuristically(
        cls,
        question: str,
        available_columns: List[str],
    ) -> StructuredAnalysisPlan:
        """
        Fast, zero-LLM-cost heuristic planner for common analytical questions.
        """
        q_lower = question.lower()
        cols_lower = {str(c).lower(): str(c) for c in available_columns}

        # 1. Check for Highest / Lowest / Maximum / Minimum (Top N)
        if any(w in q_lower for w in ["highest", "maximum", "max", "top", "largest", "peak"]):
            target_col = cls._extract_matched_column(q_lower, cols_lower)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=False,
                limit=1 if "which" in q_lower or "who" in q_lower else 5,
            )

        if any(w in q_lower for w in ["lowest", "minimum", "min", "smallest", "bottom"]):
            target_col = cls._extract_matched_column(q_lower, cols_lower)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=True,
                limit=1 if "which" in q_lower or "who" in q_lower else 5,
            )

        # 2. Check for Average / Mean
        if any(w in q_lower for w in ["average", "avg", "mean"]):
            target_col = cls._extract_matched_column(q_lower, cols_lower)
            filters = cls._extract_simple_filters(q_lower, cols_lower)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.AGGREGATION,
                aggregation_func=AggregationFunction.MEAN,
                target_column=target_col,
                filters=filters,
            )

        # 3. Check for Sum / Total Revenue
        if any(w in q_lower for w in ["total", "sum", "overall"]):
            target_col = cls._extract_matched_column(q_lower, cols_lower)
            filters = cls._extract_simple_filters(q_lower, cols_lower)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.AGGREGATION,
                aggregation_func=AggregationFunction.SUM,
                target_column=target_col,
                filters=filters,
            )

        # 4. Check for Filter & Display (e.g., "Show customers from India")
        filters = cls._extract_simple_filters(q_lower, cols_lower)
        if filters:
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.FILTER_AND_DISPLAY,
                filters=filters,
                limit=10,
            )

        # Default to Statistical Summary
        return StructuredAnalysisPlan(
            operation=AnalysisOperation.SUMMARY,
            limit=10,
        )

    @classmethod
    async def plan_with_llm(
        cls,
        question: str,
        schema_prompt: str,
        api_key: Optional[str] = None,
    ) -> StructuredAnalysisPlan:
        """
        Uses OpenAI to generate structured JSON matching the StructuredAnalysisPlan schema.
        """
        key = api_key or settings.OPENAI_API_KEY
        if not key:
            return cls.plan_heuristically(question, [])

        client = AsyncOpenAI(api_key=key)
        prompt = f"""You are a Structured Data Analysis Planner.
Your job is to translate the user's natural language question into a declarative JSON execution plan.

TABLE SCHEMA:
{schema_prompt}

USER QUESTION:
"{question}"

JSON SCHEMA SPECIFICATION:
{{
  "operation": "aggregation" | "filter_display" | "top_n" | "group_by" | "summary",
  "target_sheet": string or null,
  "filters": [
    {{
      "column": "exact_column_name",
      "operator": "eq" | "neq" | "gt" | "gte" | "lt" | "lte" | "contains" | "in",
      "value": string | number
    }}
  ],
  "aggregation_func": "sum" | "mean" | "count" | "min" | "max" | "median" | "nunique" | null,
  "target_column": "exact_column_name" or null,
  "group_by_column": "exact_column_name" or null,
  "sort_column": "exact_column_name" or null,
  "sort_ascending": boolean,
  "limit": integer
}}

Return ONLY valid JSON matching the schema above. Do not include markdown code block syntax.
"""
        try:
            res = await client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                response_format={"type": "json_object"},
            )
            raw_json = res.choices[0].message.content or "{}"
            plan_dict = json.loads(raw_json)
            return StructuredAnalysisPlan.model_validate(plan_dict)
        except Exception as exc:
            logger.warning(f"LLM planning fallback to heuristics due to: {exc}")
            return cls.plan_heuristically(question, [])

    @staticmethod
    def _extract_matched_column(q_lower: str, cols_lower: Dict[str, str]) -> Optional[str]:
        for c_low, orig in cols_lower.items():
            if c_low in q_lower or orig.lower() in q_lower:
                return orig
        return None

    @staticmethod
    def _extract_simple_filters(q_lower: str, cols_lower: Dict[str, str]) -> List[FilterClause]:
        filters: List[FilterClause] = []
        # Pattern for year (e.g. 2025, 2024, in 2025)
        year_match = re.search(r"\b(20\d\d)\b", q_lower)
        if year_match:
            year_val = year_match.group(1)
            for c_low, orig in cols_lower.items():
                if "year" in c_low or "date" in c_low:
                    filters.append(FilterClause(column=orig, operator=ComparisonOp.EQUALS, value=year_val))
                    break

        # Pattern for 'from <Country/Value>' or 'where <Col> == <Val>'
        from_match = re.search(r"\bfrom\s+([A-Za-z0-9\s]+)", q_lower)
        if from_match:
            val = from_match.group(1).strip()
            for c_low, orig in cols_lower.items():
                if any(term in c_low for term in ["country", "region", "city", "location", "state", "origin"]):
                    filters.append(FilterClause(column=orig, operator=ComparisonOp.EQUALS, value=val))
                    break

        return filters
