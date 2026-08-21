import logging
import re
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from app.core.exceptions import AppException, BadRequestException
from app.services.structured_analysis.models import (
    AggregationFunction,
    AnalysisOperation,
    ComparisonOp,
    FilterClause,
    StructuredAnalysisPlan,
    StructuredAnalysisResult,
)

logger = logging.getLogger("rag_chatbot.structured_analysis.executor")


class SafeDataExecutor:
    """
    Secure, deterministic Pandas execution engine.
    Applies validated operations directly via Python API without arbitrary code execution.
    """

    @classmethod
    def execute_plan(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str] = None,
    ) -> StructuredAnalysisResult:
        """
        Executes a declarative structured analysis plan on a Pandas DataFrame.
        """
        if df.empty:
            return StructuredAnalysisResult(
                success=False,
                operation=plan.operation.value,
                result_data=None,
                formatted_summary="The tabular dataset is empty.",
                row_count=0,
                source_filename=filename,
                source_sheet=sheet_name,
                error="Empty DataFrame",
            )

        # Work on a copy
        working_df = df.copy()

        # Step 1: Validate and Apply Filters
        try:
            working_df = cls._apply_filters(working_df, plan.filters)
        except Exception as exc:
            logger.error(f"Error applying filters: {exc}", exc_info=True)
            return StructuredAnalysisResult(
                success=False,
                operation=plan.operation.value,
                result_data=None,
                formatted_summary=f"Filter execution error: {str(exc)}",
                row_count=len(df),
                source_filename=filename,
                source_sheet=sheet_name,
                error=str(exc),
            )

        row_count = len(working_df)
        if row_count == 0:
            return StructuredAnalysisResult(
                success=True,
                operation=plan.operation.value,
                result_data=[],
                formatted_summary="No rows matched the specified filter criteria.",
                row_count=0,
                source_filename=filename,
                source_sheet=sheet_name,
            )

        # Step 2: Execute Requested Operation
        try:
            if plan.operation == AnalysisOperation.AGGREGATION:
                return cls._execute_aggregation(working_df, plan, filename, sheet_name)
            elif plan.operation == AnalysisOperation.GROUP_BY:
                return cls._execute_group_by(working_df, plan, filename, sheet_name)
            elif plan.operation == AnalysisOperation.TOP_N:
                return cls._execute_top_n(working_df, plan, filename, sheet_name)
            elif plan.operation == AnalysisOperation.FILTER_AND_DISPLAY:
                return cls._execute_filter_and_display(working_df, plan, filename, sheet_name)
            elif plan.operation == AnalysisOperation.SUMMARY:
                return cls._execute_summary(working_df, plan, filename, sheet_name)
            else:
                raise BadRequestException(f"Unsupported analysis operation: {plan.operation}")

        except Exception as exc:
            logger.error(f"Execution failed for operation '{plan.operation}': {exc}", exc_info=True)
            return StructuredAnalysisResult(
                success=False,
                operation=plan.operation.value,
                result_data=None,
                formatted_summary=f"Analysis calculation error: {str(exc)}",
                row_count=row_count,
                source_filename=filename,
                source_sheet=sheet_name,
                error=str(exc),
            )

    @classmethod
    def _apply_filters(cls, df: pd.DataFrame, filters: List[FilterClause]) -> pd.DataFrame:
        """Applies validated comparison operations."""
        current_df = df
        for f in filters:
            col = cls._find_column(current_df, f.column)
            if not col:
                raise BadRequestException(f"Column '{f.column}' does not exist in dataset. Available: {list(current_df.columns)}")

            op = f.operator
            val = f.value

            if op == ComparisonOp.EQUALS:
                current_df = current_df[current_df[col].astype(str).str.strip().str.lower() == str(val).strip().lower()]
            elif op == ComparisonOp.NOT_EQUALS:
                current_df = current_df[current_df[col].astype(str).str.strip().str.lower() != str(val).strip().lower()]
            elif op == ComparisonOp.CONTAINS:
                current_df = current_df[current_df[col].astype(str).str.contains(str(val), case=False, na=False)]
            elif op == ComparisonOp.STARTS_WITH:
                current_df = current_df[current_df[col].astype(str).str.startswith(str(val), na=False)]
            elif op in (ComparisonOp.GREATER_THAN, ComparisonOp.GREATER_EQUAL, ComparisonOp.LESS_THAN, ComparisonOp.LESS_EQUAL):
                numeric_col = pd.to_numeric(current_df[col], errors="coerce")
                numeric_val = float(val)
                if op == ComparisonOp.GREATER_THAN:
                    current_df = current_df[numeric_col > numeric_val]
                elif op == ComparisonOp.GREATER_EQUAL:
                    current_df = current_df[numeric_col >= numeric_val]
                elif op == ComparisonOp.LESS_THAN:
                    current_df = current_df[numeric_col < numeric_val]
                elif op == ComparisonOp.LESS_EQUAL:
                    current_df = current_df[numeric_col <= numeric_val]
            elif op == ComparisonOp.IN:
                val_list = val if isinstance(val, list) else [val]
                current_df = current_df[current_df[col].isin(val_list)]

        return current_df

    @classmethod
    def _execute_aggregation(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str],
    ) -> StructuredAnalysisResult:
        """Executes single column mathematical aggregation (sum, mean, max, min, count)."""
        target_col = cls._find_column(df, plan.target_column) if plan.target_column else df.select_dtypes(include=[np.number]).columns[0]
        if not target_col:
            raise BadRequestException("A valid target column must be specified for aggregation.")

        func = plan.aggregation_func or AggregationFunction.SUM
        series = pd.to_numeric(df[target_col], errors="coerce").dropna()

        if func == AggregationFunction.SUM:
            val = float(series.sum())
            summary = f"Total Sum of '{target_col}': {val:,.2f}"
        elif func in (AggregationFunction.MEAN, AggregationFunction.MEDIAN):
            val = float(series.mean() if func == AggregationFunction.MEAN else series.median())
            summary = f"Average (Mean) of '{target_col}': {val:,.2f}"
        elif func == AggregationFunction.MAX:
            val = float(series.max())
            summary = f"Maximum value in '{target_col}': {val:,.2f}"
        elif func == AggregationFunction.MIN:
            val = float(series.min())
            summary = f"Minimum value in '{target_col}': {val:,.2f}"
        elif func == AggregationFunction.COUNT:
            val = int(len(series))
            summary = f"Total Count for '{target_col}': {val}"
        elif func == AggregationFunction.UNIQUE_COUNT:
            val = int(df[target_col].nunique())
            summary = f"Distinct Unique Count in '{target_col}': {val}"
        else:
            val = float(series.sum())
            summary = f"Calculated result for '{target_col}': {val:,.2f}"

        return StructuredAnalysisResult(
            success=True,
            operation="aggregation",
            result_data={"column": target_col, "function": func.value, "value": val},
            formatted_summary=summary,
            row_count=len(df),
            source_filename=filename,
            source_sheet=sheet_name,
        )

    @classmethod
    def _execute_top_n(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str],
    ) -> StructuredAnalysisResult:
        """Sorts and retrieves Top-N rows with offset support."""
        sort_col = cls._find_column(df, plan.sort_column or plan.target_column)
        if not sort_col:
            num_cols = df.select_dtypes(include=[np.number]).columns
            sort_col = num_cols[0] if len(num_cols) > 0 else df.columns[0]

        sorted_df = df.sort_values(
            by=sort_col,
            ascending=plan.sort_ascending,
            key=lambda x: pd.to_numeric(x, errors="coerce"),
        )

        if plan.offset > 0:
            sorted_df = sorted_df.iloc[plan.offset : plan.offset + plan.limit]
        else:
            sorted_df = sorted_df.head(plan.limit)

        records = sorted_df.to_dict(orient="records")
        md_table = sorted_df.to_markdown(index=False)
        order_str = "lowest" if plan.sort_ascending else "highest"
        
        if plan.offset == 1 and plan.limit == 1:
            summary = f"Rank #2 (Second {order_str}) record sorted by '{sort_col}':\n\n{md_table}"
        else:
            summary = f"Top {len(sorted_df)} records sorted by {order_str} '{sort_col}':\n\n{md_table}"

        return StructuredAnalysisResult(
            success=True,
            operation="top_n",
            result_data=records,
            formatted_summary=summary,
            row_count=len(sorted_df),
            source_filename=filename,
            source_sheet=sheet_name,
        )

    @classmethod
    def _execute_group_by(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str],
    ) -> StructuredAnalysisResult:
        """Executes Group By aggregation."""
        grp_col = cls._find_column(df, plan.group_by_column)
        target_col = cls._find_column(df, plan.target_column)

        if not grp_col or not target_col:
            raise BadRequestException("Both group_by_column and target_column are required for Group By analysis.")

        func = plan.aggregation_func.value if plan.aggregation_func else "sum"
        numeric_df = df.copy()
        numeric_df[target_col] = pd.to_numeric(numeric_df[target_col], errors="coerce")

        grouped = numeric_df.groupby(grp_col)[target_col].agg(func).reset_index()
        grouped = grouped.sort_values(by=target_col, ascending=False).head(plan.limit)

        records = grouped.to_dict(orient="records")
        md_table = grouped.to_markdown(index=False)
        summary = f"Grouped analysis of '{target_col}' ({func}) by '{grp_col}':\n\n{md_table}"

        return StructuredAnalysisResult(
            success=True,
            operation="group_by",
            result_data=records,
            formatted_summary=summary,
            row_count=len(grouped),
            source_filename=filename,
            source_sheet=sheet_name,
        )

    @classmethod
    def _execute_filter_and_display(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str],
    ) -> StructuredAnalysisResult:
        """Returns filtered slice formatted as a markdown table."""
        sliced = df.head(plan.limit)
        records = sliced.to_dict(orient="records")
        md_table = sliced.to_markdown(index=False)
        summary = f"Filtered matching rows ({len(df)} total matching records):\n\n{md_table}"

        return StructuredAnalysisResult(
            success=True,
            operation="filter_display",
            result_data=records,
            formatted_summary=summary,
            row_count=len(df),
            source_filename=filename,
            source_sheet=sheet_name,
        )

    @classmethod
    def _execute_summary(
        cls,
        df: pd.DataFrame,
        plan: StructuredAnalysisPlan,
        filename: str,
        sheet_name: Optional[str],
    ) -> StructuredAnalysisResult:
        """Returns comprehensive dataset structural profile and sample records."""
        col_list = [f"`{c}` ({str(df[c].dtype)})" for c in df.columns]
        sample_md = df.head(3).to_markdown(index=False)
        summary = (
            f"Dataset Profile: **{len(df)} rows, {len(df.columns)} columns**\n\n"
            f"**Columns:**\n" + "\n".join([f"- {c}" for c in col_list]) + "\n\n"
            f"**Sample Records:**\n\n{sample_md}"
        )

        return StructuredAnalysisResult(
            success=True,
            operation="summary",
            result_data=df.head(5).to_dict(orient="records"),
            formatted_summary=summary,
            row_count=len(df),
            source_filename=filename,
            source_sheet=sheet_name,
        )

    @staticmethod
    def _find_column(df: pd.DataFrame, target_name: Optional[str]) -> Optional[str]:
        """Case-insensitive fuzzy match with normalization."""
        if not target_name:
            return None
        target_clean = re.sub(r"[_\s\-\.\(\)]+", "", str(target_name).lower().strip())
        for col in df.columns:
            col_clean = re.sub(r"[_\s\-\.\(\)]+", "", str(col).lower().strip())
            if col_clean == target_clean:
                return str(col)
        # Partial containment check
        for col in df.columns:
            col_clean = re.sub(r"[_\s\-\.\(\)]+", "", str(col).lower().strip())
            if target_clean in col_clean or col_clean in target_clean:
                return str(col)
        return None
