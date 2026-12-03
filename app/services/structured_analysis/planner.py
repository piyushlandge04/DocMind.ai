import json
import logging
import re
from typing import Any, Dict, List, Optional, Set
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


def _norm(name: str) -> str:
    """Normalize string for robust column matching."""
    return re.sub(r"[_\s\-\.\(\)]+", "", name.lower().strip())


class QueryPlanner:
    """
    Translates natural language questions into safe, declarative StructuredAnalysisPlan instances.
    Supports heuristic extraction with schema awareness and conversation context,
    plus LLM-assisted JSON schema extraction fallback.
    """

    # Common semantic synonyms mapped to concept categories
    SYNONYM_MAP = {
        "credit_limit": ["creditlimit", "credit", "creditmax", "limit"],
        "fare": ["fare", "ticketfare", "ticketprice", "price", "cost", "fee", "amount"],
        "sales": ["sales", "revenue", "totalsales", "turnover", "income", "amount"],
        "age": ["age", "years", "dob"],
        "survived": ["survived", "survival", "survivor", "alive"],
        "pclass": ["pclass", "passengerclass", "class", "ticketclass"],
        "customer": ["customername", "customer", "client", "company", "name", "passengerid", "passenger", "id"],
        "name": ["name", "fullname", "passengername", "customername", "clientname"],
        "buy_price": ["buyprice", "costprice", "purchaseprice", "buyingprice", "price"],
    }

    @classmethod
    def plan_heuristically(
        cls,
        question: str,
        available_columns: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
        numeric_columns: Optional[Set[str]] = None,
    ) -> StructuredAnalysisPlan:
        """
        Fast, zero-LLM-cost heuristic planner with fuzzy column mapping and follow-up support.
        """
        q_lower = question.lower().strip()
        cols = [str(c) for c in available_columns]
        cols_norm = {_norm(c): c for c in cols}

        # Check follow-up context if query is short / refers to prior context (e.g. "what about the second highest?", "show me the top 5", "what percentage is that?")
        prior_context = ""
        if conversation_history:
            for m in reversed(conversation_history[-4:]):
                if m.get("role") in ("user", "assistant") and m.get("content"):
                    prior_context += " " + m["content"].lower()

        full_context_q = (q_lower + " " + prior_context).strip()

        # 1. Detect Ranking / Ordinals (Second highest, 3rd, Top N)
        is_second_highest = bool(re.search(r"\b(second|2nd)\s+(highest|max|top|most|largest)\b", q_lower))
        is_third_highest = bool(re.search(r"\b(third|3rd)\s+(highest|max|top|most|largest)\b", q_lower))
        is_lowest = bool(re.search(r"\b(lowest|minimum|min|smallest|bottom|least)\b", q_lower))
        is_highest = bool(re.search(r"\b(highest|maximum|max|top|largest|peak|most|greatest)\b", q_lower))

        top_n_match = re.search(r"\b(top|bottom|first|last)\s+(\d+)\b", q_lower)

        if is_second_highest:
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns) or cls._find_target_column(full_context_q, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=False,
                offset=1,
                limit=1,
            )

        if is_third_highest:
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns) or cls._find_target_column(full_context_q, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=False,
                offset=2,
                limit=1,
            )

        if top_n_match:
            n_count = min(int(top_n_match.group(2)), 100)
            is_bot = "bottom" in top_n_match.group(1) or "last" in top_n_match.group(1)
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns) or cls._find_target_column(full_context_q, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=is_bot,
                limit=n_count,
            )

        if is_highest or is_lowest:
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            limit = 1 if any(w in q_lower for w in ["which", "who", "what person", "what customer", "single", "the highest", "the lowest"]) else 5
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.TOP_N,
                sort_column=target_col,
                target_column=target_col,
                sort_ascending=is_lowest,
                limit=limit,
            )

        # 2. Check for Average / Mean
        if any(w in q_lower for w in ["average", "avg", "mean"]):
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            filters = cls._extract_filters(q_lower, cols, cols_norm)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.AGGREGATION,
                aggregation_func=AggregationFunction.MEAN,
                target_column=target_col,
                filters=filters,
            )

        # 3. Check for Total / Sum
        if any(w in q_lower for w in ["total", "sum", "overall", "aggregate", "revenue"]):
            target_col = cls._find_target_column(q_lower, cols, cols_norm, prefer_numeric=True, numeric_columns=numeric_columns)
            filters = cls._extract_filters(q_lower, cols, cols_norm)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.AGGREGATION,
                aggregation_func=AggregationFunction.SUM,
                target_column=target_col,
                filters=filters,
            )

        # 4. Check for Count / How many / Survived count
        if any(w in q_lower for w in ["how many", "count", "number of", "survived", "percentage", "proportion"]):
            target_col = cls._find_target_column(q_lower, cols, cols_norm)
            filters = cls._extract_filters(q_lower, cols, cols_norm)
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.AGGREGATION,
                aggregation_func=AggregationFunction.COUNT,
                target_column=target_col,
                filters=filters,
            )

        # 5. Check for Filter & Display (e.g., "Show customers where credit limit > 25000" or "from India")
        filters = cls._extract_filters(q_lower, cols, cols_norm)
        if filters:
            return StructuredAnalysisPlan(
                operation=AnalysisOperation.FILTER_AND_DISPLAY,
                filters=filters,
                limit=15,
            )

        # 6. Default to summary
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
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> StructuredAnalysisPlan:
        """
        Uses LLM (Gemini/OpenAI) to generate validated JSON plan matching the StructuredAnalysisPlan schema.
        """
        key = api_key or settings.OPENAI_API_KEY
        if not key or key.startswith("your-"):
            return cls.plan_heuristically(question, [])

        base_url = settings.OPENAI_BASE_URL
        if key.startswith("AQ.") and not base_url:
            base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        elif key.startswith("sk-or-v1-") and not base_url:
            base_url = "https://openrouter.ai/api/v1"

        client = AsyncOpenAI(api_key=key, base_url=base_url)

        history_str = ""
        if conversation_history:
            history_str = "RECENT CONVERSATION HISTORY:\n" + "\n".join([
                f"{m.get('role', 'user')}: {m.get('content', '')}"
                for m in conversation_history[-4:]
            ]) + "\n\n"

        prompt = f"""You are a Structured Data Analysis Planner.
Translate the user's natural language question into a declarative JSON execution plan for a Pandas dataset.

TABLE SCHEMA:
{schema_prompt}

{history_str}USER QUESTION:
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
  "offset": integer,
  "limit": integer
}}

RULES:
- Match column names strictly to the columns listed in the schema.
- For questions like "Which customer has the highest credit limit?", sort by the credit limit column descending, limit=1.
- For questions like "Who is the second highest?", offset=1, limit=1.
- For "average sales", operation="aggregation", aggregation_func="mean", target_column="sales".
- Return ONLY the JSON object. Do not include markdown code block syntax.
"""
        candidates = [settings.LLM_MODEL]
        if key.startswith("AQ."):
            for backup in ["gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]:
                if backup not in candidates:
                    candidates.append(backup)

        last_exc: Optional[Exception] = None
        for current_model in candidates:
            try:
                res = await client.chat.completions.create(
                    model=current_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.0,
                )
                raw_text = (res.choices[0].message.content or "").strip()
                if not raw_text:
                    continue
                raw_text = re.sub(r"^```json\s*", "", raw_text)
                raw_text = re.sub(r"```$", "", raw_text.strip())
                plan_dict = json.loads(raw_text)
                return StructuredAnalysisPlan.model_validate(plan_dict)
            except Exception as exc:
                last_exc = exc
                continue

        logger.warning(f"LLM planning fallback to heuristics due to: {last_exc}")
        return cls.plan_heuristically(question, [])

    @classmethod
    def _find_target_column(
        cls,
        q_lower: str,
        cols: List[str],
        cols_norm: Dict[str, str],
        prefer_numeric: bool = False,
        numeric_columns: Optional[Set[str]] = None,
    ) -> Optional[str]:
        """Finds target metric column using scored normalized matching, numeric preference, and synonym mappings."""
        q_norm = _norm(q_lower)
        candidates: List[tuple[Any, str]] = []

        # Detect position of ranking/aggregation cue words so metrics mentioned after them score higher than subject nouns before them
        cue_match = re.search(r"\b(highest|maximum|max|top|largest|lowest|minimum|min|smallest|average|avg|mean|total|sum|aggregate)\b", q_lower)
        cue_pos = cue_match.start() if cue_match else -1

        for norm_col, orig_col in cols_norm.items():
            if not norm_col:
                continue
            word_pattern = rf"\b{re.escape(orig_col.lower())}\b"
            word_hit = re.search(word_pattern, q_lower)
            norm_hit = norm_col in q_norm if len(norm_col) >= 3 else bool(word_hit)
            if not (word_hit or norm_hit):
                continue

            is_num = 1 if (prefer_numeric and numeric_columns and orig_col in numeric_columns) else 0
            pos = word_hit.start() if word_hit else q_norm.find(norm_col)
            after_cue = 1 if (cue_pos >= 0 and word_hit and word_hit.start() > cue_pos) else 0
            is_exact_word = 1 if word_hit else 0
            candidates.append(((is_num, after_cue, is_exact_word, len(norm_col), pos), orig_col))

        if candidates:
            candidates.sort(key=lambda item: item[0], reverse=True)
            return candidates[0][1]

        # 2. Check synonyms (also prioritizing numeric columns when prefer_numeric=True)
        syn_matches: List[tuple[int, str]] = []
        for _concept, syn_list in cls.SYNONYM_MAP.items():
            if any(syn in q_lower or syn in q_norm for syn in syn_list):
                for syn in syn_list:
                    if syn in cols_norm:
                        orig = cols_norm[syn]
                        is_num = 1 if (prefer_numeric and numeric_columns and orig in numeric_columns) else 0
                        syn_matches.append((is_num, orig))
                for norm_col, orig_col in cols_norm.items():
                    if any(syn in norm_col for syn in syn_list):
                        is_num = 1 if (prefer_numeric and numeric_columns and orig_col in numeric_columns) else 0
                        syn_matches.append((is_num, orig_col))

        if syn_matches:
            syn_matches.sort(key=lambda item: item[0], reverse=True)
            return syn_matches[0][1]

        return None

    @classmethod
    def _extract_filters(
        cls,
        q_lower: str,
        cols: List[str],
        cols_norm: Dict[str, str],
    ) -> List[FilterClause]:
        """Extracts filter conditions like 'credit limit > 25000', 'from India', 'survived == 1'."""
        filters: List[FilterClause] = []

        # 1. Numerical comparison (above/greater than/less than/above 25000)
        num_filter_match = re.search(
            r"([a-z_\s]+)\s+(is\s+)?(above|greater than|>|>=|exceeding|more than|over|below|less than|<|<=|under|equal to|==|=)\s+\$?([0-9]+(?:\.[0-9]+)?)",
            q_lower,
        )
        if num_filter_match:
            raw_col = num_filter_match.group(1).strip()
            raw_op = num_filter_match.group(3).strip()
            raw_val = float(num_filter_match.group(4))

            matched_col = cls._find_target_column(raw_col, cols, cols_norm)
            if matched_col:
                op = ComparisonOp.GREATER_THAN if any(w in raw_op for w in ["above", "greater", ">", "exceeding", "more", "over"]) else ComparisonOp.LESS_THAN
                filters.append(FilterClause(column=matched_col, operator=op, value=raw_val))

        # 2. Class / Category filters (e.g. 'first class' -> Pclass == 1, 'survived' -> Survived == 1)
        if "first class" in q_lower or "1st class" in q_lower:
            pclass_col = cls._find_target_column("pclass", cols, cols_norm)
            if pclass_col:
                filters.append(FilterClause(column=pclass_col, operator=ComparisonOp.EQUALS, value=1))
        elif "second class" in q_lower or "2nd class" in q_lower:
            pclass_col = cls._find_target_column("pclass", cols, cols_norm)
            if pclass_col:
                filters.append(FilterClause(column=pclass_col, operator=ComparisonOp.EQUALS, value=2))
        elif "third class" in q_lower or "3rd class" in q_lower:
            pclass_col = cls._find_target_column("pclass", cols, cols_norm)
            if pclass_col:
                filters.append(FilterClause(column=pclass_col, operator=ComparisonOp.EQUALS, value=3))

        if "how many survived" in q_lower or "passengers survived" in q_lower or "who survived" in q_lower:
            survived_col = cls._find_target_column("survived", cols, cols_norm)
            if survived_col:
                filters.append(FilterClause(column=survived_col, operator=ComparisonOp.EQUALS, value=1))

        # 3. Location / Country filters ('from India', 'in London')
        loc_match = re.search(r"\b(from|in|at)\s+([A-Za-z0-9\s]+?)(?:\.|\?|$|\s+and|\s+where)", q_lower)
        if loc_match:
            loc_val = loc_match.group(2).strip()
            if loc_val and loc_val not in ["the", "this", "file", "csv", "table"]:
                for norm_c, orig_c in cols_norm.items():
                    if any(w in norm_c for w in ["country", "region", "city", "location", "state", "origin", "embarked", "port"]):
                        filters.append(FilterClause(column=orig_c, operator=ComparisonOp.CONTAINS, value=loc_val))
                        break

        # 4. Year / Date filters ('in 2025', 'for 2024', '2025')
        year_match = re.search(r"\b(in|for|of)?\s*(20\d\d|19\d\d)\b", q_lower)
        if year_match:
            year_val = year_match.group(2).strip()
            for norm_c, orig_c in cols_norm.items():
                if any(w in norm_c for w in ["year", "date"]):
                    filters.append(FilterClause(column=orig_c, operator=ComparisonOp.EQUALS, value=year_val))
                    break

        return filters

