import logging
import os
from typing import Any, Dict, List, Optional
import pandas as pd
from app.core.exceptions import AppException
from app.services.base import BaseService
from app.services.structured_analysis.classifier import IntentClassifier
from app.services.structured_analysis.executor import SafeDataExecutor
from app.services.structured_analysis.models import (
    AnalysisOperation,
    QuestionIntent,
    StructuredAnalysisPlan,
    StructuredAnalysisResult,
)
from app.services.structured_analysis.planner import QueryPlanner
from app.services.structured_analysis.schema_inspector import SchemaInspector

logger = logging.getLogger("rag_chatbot.structured_analysis")


class StructuredDataService(BaseService):
    """
    Intelligent Structured Data Analysis Service for Excel & CSV files.
    Works alongside semantic RAG to guarantee mathematically accurate calculations without code execution.
    """

    def __init__(self):
        self.classifier = IntentClassifier()
        self.inspector = SchemaInspector()
        self.executor = SafeDataExecutor()
        self.planner = QueryPlanner()

    def classify_intent(
        self,
        question: str,
        available_file_types: Optional[List[str]] = None,
    ) -> QuestionIntent:
        """Classifies query into Semantic RAG or Structured Analysis."""
        return self.classifier.classify(question, available_file_types)

    async def analyze_file(
        self,
        storage_path: str,
        filename: str,
        question: str,
        target_sheet: Optional[str] = None,
        custom_plan: Optional[StructuredAnalysisPlan] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> StructuredAnalysisResult:
        """
        Executes safe analytical queries directly on tabular files.

        Args:
            storage_path: Local path to the .xlsx, .xls, or .csv file.
            filename: Original document filename.
            question: User's query.
            target_sheet: Optional sheet name for Excel workbooks.
            custom_plan: Optional pre-constructed plan.

        Returns:
            StructuredAnalysisResult: Exact calculations, markdown tables, and metadata.
        """
        if not os.path.exists(storage_path):
            raise AppException(f"Target tabular file '{filename}' was not found.")

        ext = storage_path.lower().split(".")[-1]

        # 1. Load DataFrame safely
        df: pd.DataFrame
        resolved_sheet: Optional[str] = target_sheet
        try:
            if ext in ("xlsx", "xls"):
                excel_engine = "xlrd" if ext == "xls" else "openpyxl"
                excel_file = pd.ExcelFile(storage_path, engine=excel_engine)
                sheet_to_use = target_sheet if (target_sheet and target_sheet in excel_file.sheet_names) else excel_file.sheet_names[0]
                df = pd.read_excel(excel_file, sheet_name=sheet_to_use)
                resolved_sheet = sheet_to_use
            elif ext == "csv":
                df = pd.read_csv(storage_path)
                resolved_sheet = None
            else:
                raise AppException(f"Unsupported tabular format for data analysis: {ext}")
        except Exception as exc:
            logger.error(f"Failed to load tabular data from '{filename}': {exc}", exc_info=True)
            raise AppException(f"Could not load data for analysis: {str(exc)}")

        # 2. Build Plan (Heuristic or Provided or LLM Fallback)
        if custom_plan:
            plan = custom_plan
        else:
            numeric_cols = set(str(c) for c in df.select_dtypes(include=["number"]).columns)
            plan = self.planner.plan_heuristically(
                question=question,
                available_columns=list(df.columns),
                conversation_history=conversation_history,
                numeric_columns=numeric_cols,
            )

            # If heuristic did not identify a target column for an analytical question, attempt LLM planning
            if not plan.target_column and plan.operation in (AnalysisOperation.TOP_N, AnalysisOperation.AGGREGATION):
                try:
                    schema_info = self.inspector.inspect_file(storage_path, filename)
                    schema_str = self.inspector.format_schema_for_prompt([schema_info])
                    llm_plan = await self.planner.plan_with_llm(
                        question=question,
                        schema_prompt=schema_str,
                        conversation_history=conversation_history,
                    )
                    if llm_plan and (llm_plan.target_column or llm_plan.sort_column or llm_plan.filters):
                        plan = llm_plan
                except Exception as exc:
                    logger.debug(f"LLM planning fallback skipped: {exc}")

        logger.info(f"Executing secure analysis plan on '{filename}' (Op={plan.operation}, Target={plan.target_column}, Offset={plan.offset}, Limit={plan.limit})")

        # 3. Execute with SafeDataExecutor
        result = self.executor.execute_plan(
            df=df,
            plan=plan,
            filename=filename,
            sheet_name=resolved_sheet,
        )

        return result
