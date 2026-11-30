"""Earnings intelligence service.

Orchestrates earnings call processing, management guidance extraction,
guidance outcome tracking, and earnings summaries. All data is
source-attributed — never fabricated (Master Prompt §10, §F, §G).

Does NOT automatically label management as dishonest when guidance is
missed — considers context, changed circumstances, and conditional
statements.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.domain.earnings.models import (
    EarningsCall,
    GuidanceOutcome,
    GuidanceStatus,
    ManagementGuidance,
)
from app.repositories import earnings as earnings_repo
from app.schemas.earnings import (
    EarningsCallCreate,
    EarningsCallUpdate,
    GuidanceOutcomeCreate,
    ManagementGuidanceCreate,
    ManagementGuidanceUpdate,
)

logger = logging.getLogger("finlens.services.earnings")


class EarningsService:
    """Service for earnings call intelligence operations."""

    # ------------------------------------------------------------------
    # Earnings Call CRUD
    # ------------------------------------------------------------------

    @staticmethod
    async def create_earnings_call(
        data: EarningsCallCreate,
    ) -> Dict[str, Any]:
        call_data = {
            **data.model_dump(),
            "is_processed": False,
            "processing_status": "pending",
        }
        created = await earnings_repo.create_earnings_call(call_data)
        return {
            "id": created.id,
            "company_id": created.company_id,
            "ticker": created.ticker,
            "call_type": created.call_type,
            "fiscal_year": created.fiscal_year,
            "quarter": created.quarter,
            "call_date": created.call_date.isoformat()
            if created.call_date
            else None,
            "transcript_url": created.transcript_url,
            "transcript_source": created.transcript_source,
            "is_processed": created.is_processed,
            "processing_status": created.processing_status,
            "created_at": created.created_at.isoformat()
            if created.created_at
            else None,
        }

    @staticmethod
    async def get_earnings_call(call_id: str) -> Optional[Dict[str, Any]]:
        call = await earnings_repo.get_earnings_call(call_id)
        if call is None:
            return None
        return {
            "id": call.id,
            "company_id": call.company_id,
            "ticker": call.ticker,
            "call_type": call.call_type,
            "fiscal_year": call.fiscal_year,
            "quarter": call.quarter,
            "call_date": call.call_date.isoformat()
            if call.call_date
            else None,
            "transcript_url": call.transcript_url,
            "transcript_source": call.transcript_source,
            "transcript_text": call.transcript_text,
            "is_processed": call.is_processed,
            "processing_status": call.processing_status,
            "processing_error": call.processing_error,
            "metadata": call.metadata,
            "created_at": call.created_at.isoformat()
            if call.created_at
            else None,
            "updated_at": call.updated_at.isoformat()
            if call.updated_at
            else None,
        }

    @staticmethod
    async def list_earnings_calls(
        company_id: Optional[str] = None,
        call_type: Optional[str] = None,
        fiscal_year: Optional[int] = None,
        is_processed: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        calls = await earnings_repo.list_earnings_calls(
            company_id=company_id,
            call_type=call_type,
            fiscal_year=fiscal_year,
            is_processed=is_processed,
            skip=skip,
            limit=limit,
        )
        total = await earnings_repo.count_earnings_calls(
            company_id=company_id,
            call_type=call_type,
            fiscal_year=fiscal_year,
            is_processed=is_processed,
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": c.id,
                    "company_id": c.company_id,
                    "ticker": c.ticker,
                    "call_type": c.call_type,
                    "fiscal_year": c.fiscal_year,
                    "quarter": c.quarter,
                    "call_date": c.call_date.isoformat()
                    if c.call_date
                    else None,
                    "transcript_url": c.transcript_url,
                    "transcript_source": c.transcript_source,
                    "is_processed": c.is_processed,
                    "processing_status": c.processing_status,
                    "created_at": c.created_at.isoformat()
                    if c.created_at
                    else None,
                }
                for c in calls
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def update_earnings_call(
        call_id: str, data: EarningsCallUpdate
    ) -> Optional[Dict[str, Any]]:
        update = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        updated = await earnings_repo.update_earnings_call(call_id, update)
        if updated is None:
            return None
        return {
            "id": updated.id,
            "company_id": updated.company_id,
            "ticker": updated.ticker,
            "call_type": updated.call_type,
            "fiscal_year": updated.fiscal_year,
            "quarter": updated.quarter,
            "call_date": updated.call_date.isoformat()
            if updated.call_date
            else None,
            "transcript_url": updated.transcript_url,
            "transcript_source": updated.transcript_source,
            "transcript_text": updated.transcript_text,
            "is_processed": updated.is_processed,
            "processing_status": updated.processing_status,
            "processing_error": updated.processing_error,
            "metadata": updated.metadata,
            "created_at": updated.created_at.isoformat()
            if updated.created_at
            else None,
            "updated_at": updated.updated_at.isoformat()
            if updated.updated_at
            else None,
        }

    # ------------------------------------------------------------------
    # Management Guidance CRUD
    # ------------------------------------------------------------------

    @staticmethod
    async def create_management_guidance(
        data: ManagementGuidanceCreate,
    ) -> Dict[str, Any]:
        guidance_data = {
            **data.model_dump(),
        }
        created = await earnings_repo.create_management_guidance(guidance_data)
        return {
            "id": created.id,
            "earnings_call_id": created.earnings_call_id,
            "company_id": created.company_id,
            "ticker": created.ticker,
            "guidance_category": created.guidance_category,
            "statement_text": created.statement_text,
            "statement_date": created.statement_date.isoformat()
            if created.statement_date
            else None,
            "expected_value": created.expected_value,
            "expected_value_unit": created.expected_value_unit,
            "target_period": created.target_period,
            "conditions": created.conditions,
            "is_explicit_numerical": created.is_explicit_numerical,
            "is_conditional": created.is_conditional,
            "is_aspirational": created.is_aspirational,
            "source_document": created.source_document,
            "source_page": created.source_page,
            "metadata": created.metadata,
            "created_at": created.created_at.isoformat()
            if created.created_at
            else None,
            "updated_at": created.updated_at.isoformat()
            if created.updated_at
            else None,
        }

    @staticmethod
    async def list_management_guidance(
        company_id: Optional[str] = None,
        guidance_category: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        guidance_list = await earnings_repo.list_management_guidance(
            company_id=company_id,
            guidance_category=guidance_category,
            skip=skip,
            limit=limit,
        )
        total = await earnings_repo.count_management_guidance(
            company_id=company_id,
            guidance_category=guidance_category,
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": g.id,
                    "earnings_call_id": g.earnings_call_id,
                    "company_id": g.company_id,
                    "ticker": g.ticker,
                    "guidance_category": g.guidance_category,
                    "statement_text": g.statement_text,
                    "statement_date": g.statement_date.isoformat()
                    if g.statement_date
                    else None,
                    "expected_value": g.expected_value,
                    "expected_value_unit": g.expected_value_unit,
                    "target_period": g.target_period,
                    "conditions": g.conditions,
                    "is_explicit_numerical": g.is_explicit_numerical,
                    "is_conditional": g.is_conditional,
                    "is_aspirational": g.is_aspirational,
                    "source_document": g.source_document,
                    "source_page": g.source_page,
                    "metadata": g.metadata,
                    "created_at": g.created_at.isoformat()
                    if g.created_at
                    else None,
                    "updated_at": g.updated_at.isoformat()
                    if g.updated_at
                    else None,
                }
                for g in guidance_list
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_management_guidance(
        guidance_id: str,
    ) -> Optional[Dict[str, Any]]:
        guidance = await earnings_repo.get_management_guidance(guidance_id)
        if guidance is None:
            return None
        return {
            "id": guidance.id,
            "earnings_call_id": guidance.earnings_call_id,
            "company_id": guidance.company_id,
            "ticker": guidance.ticker,
            "guidance_category": guidance.guidance_category,
            "statement_text": guidance.statement_text,
            "statement_date": guidance.statement_date.isoformat()
            if guidance.statement_date
            else None,
            "expected_value": guidance.expected_value,
            "expected_value_unit": guidance.expected_value_unit,
            "target_period": guidance.target_period,
            "conditions": guidance.conditions,
            "is_explicit_numerical": guidance.is_explicit_numerical,
            "is_conditional": guidance.is_conditional,
            "is_aspirational": guidance.is_aspirational,
            "source_document": guidance.source_document,
            "source_page": guidance.source_page,
            "metadata": guidance.metadata,
            "created_at": guidance.created_at.isoformat()
            if guidance.created_at
            else None,
            "updated_at": guidance.updated_at.isoformat()
            if guidance.updated_at
            else None,
        }

    @staticmethod
    async def update_management_guidance(
        guidance_id: str, data: ManagementGuidanceUpdate
    ) -> Optional[Dict[str, Any]]:
        update = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        if not update:
            return await EarningsService.get_management_guidance(guidance_id)
        update["updated_at"] = datetime.now(timezone.utc)
        from app.repositories.earnings import (
            MANAGEMENT_GUIDANCE_COLLECTION,
        )
        from app.database import get_database

        db = get_database()
        collection = db[MANAGEMENT_GUIDANCE_COLLECTION]
        from bson import ObjectId

        await collection.update_one(
            {"_id": ObjectId(guidance_id)}, {"$set": update}
        )
        return await EarningsService.get_management_guidance(guidance_id)

    # ------------------------------------------------------------------
    # Guidance Outcome CRUD
    # ------------------------------------------------------------------

    @staticmethod
    async def create_guidance_outcome(
        data: GuidanceOutcomeCreate,
    ) -> Dict[str, Any]:
        outcome_data = {
            **data.model_dump(),
        }
        created = await earnings_repo.create_guidance_outcome(outcome_data)
        return {
            "id": created.id,
            "guidance_id": created.guidance_id,
            "company_id": created.company_id,
            "ticker": created.ticker,
            "actual_value": created.actual_value,
            "actual_value_unit": created.actual_value_unit,
            "actual_period": created.actual_period,
            "outcome_date": created.outcome_date.isoformat()
            if created.outcome_date
            else None,
            "achievement_status": created.achievement_status,
            "achievement_explanation": created.achievement_explanation,
            "context_notes": created.context_notes,
            "data_source": created.data_source,
            "metadata": created.metadata,
            "created_at": created.created_at.isoformat()
            if created.created_at
            else None,
            "updated_at": created.updated_at.isoformat()
            if created.updated_at
            else None,
        }

    @staticmethod
    async def list_guidance_outcomes(
        company_id: Optional[str] = None,
        achievement_status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        outcomes = await earnings_repo.list_guidance_outcomes(
            company_id=company_id,
            achievement_status=achievement_status,
            skip=skip,
            limit=limit,
        )
        total = await earnings_repo.count_guidance_outcomes(
            company_id=company_id,
            achievement_status=achievement_status,
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": o.id,
                    "guidance_id": o.guidance_id,
                    "company_id": o.company_id,
                    "ticker": o.ticker,
                    "actual_value": o.actual_value,
                    "actual_value_unit": o.actual_value_unit,
                    "actual_period": o.actual_period,
                    "outcome_date": o.outcome_date.isoformat()
                    if o.outcome_date
                    else None,
                    "achievement_status": o.achievement_status,
                    "achievement_explanation": o.achievement_explanation,
                    "context_notes": o.context_notes,
                    "data_source": o.data_source,
                    "metadata": o.metadata,
                    "created_at": o.created_at.isoformat()
                    if o.created_at
                    else None,
                    "updated_at": o.updated_at.isoformat()
                    if o.updated_at
                    else None,
                }
                for o in outcomes
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_guidance_outcome(
        outcome_id: str,
    ) -> Optional[Dict[str, Any]]:
        outcome = await earnings_repo.get_guidance_outcome(outcome_id)
        if outcome is None:
            return None
        return {
            "id": outcome.id,
            "guidance_id": outcome.guidance_id,
            "company_id": outcome.company_id,
            "ticker": outcome.ticker,
            "actual_value": outcome.actual_value,
            "actual_value_unit": outcome.actual_value_unit,
            "actual_period": outcome.actual_period,
            "outcome_date": outcome.outcome_date.isoformat()
            if outcome.outcome_date
            else None,
            "achievement_status": outcome.achievement_status,
            "achievement_explanation": outcome.achievement_explanation,
            "context_notes": outcome.context_notes,
            "data_source": outcome.data_source,
            "metadata": outcome.metadata,
            "created_at": outcome.created_at.isoformat()
            if outcome.created_at
            else None,
            "updated_at": outcome.updated_at.isoformat()
            if outcome.updated_at
            else None,
        }

    @staticmethod
    async def get_guidance_outcome_by_guidance(
        guidance_id: str,
    ) -> Optional[Dict[str, Any]]:
        outcome = await earnings_repo.get_guidance_outcome_by_guidance(guidance_id)
        if outcome is None:
            return None
        return {
            "id": outcome.id,
            "guidance_id": outcome.guidance_id,
            "company_id": outcome.company_id,
            "ticker": outcome.ticker,
            "actual_value": outcome.actual_value,
            "actual_value_unit": outcome.actual_value_unit,
            "actual_period": outcome.actual_period,
            "outcome_date": outcome.outcome_date.isoformat()
            if outcome.outcome_date
            else None,
            "achievement_status": outcome.achievement_status,
            "achievement_explanation": outcome.achievement_explanation,
            "context_notes": outcome.context_notes,
            "data_source": outcome.data_source,
            "metadata": outcome.metadata,
            "created_at": outcome.created_at.isoformat()
            if outcome.created_at
            else None,
            "updated_at": outcome.updated_at.isoformat()
            if outcome.updated_at
            else None,
        }

    # ------------------------------------------------------------------
    # Earnings Call Processing
    # ------------------------------------------------------------------

    @staticmethod
    async def process_earnings_call(
        call_id: str,
        extract_guidance: bool = True,
        generate_summary: bool = True,
    ) -> Dict[str, Any]:
        """Process an earnings call: extract transcript, guidance, summary.

        Does NOT use the LLM for arithmetic. Guidance extraction is
        rule-based where possible.
        """
        from app.repositories.earnings import EARNINGS_CALLS_COLLECTION
        from app.database import get_database
        from bson import ObjectId

        db = get_database()
        collection = db[EARNINGS_CALLS_COLLECTION]

        # Mark as processing
        await collection.update_one(
            {"_id": ObjectId(call_id)},
            {
                "$set": {
                    "processing_status": "processing",
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )

        errors: List[str] = []
        guidance_extracted = 0
        summary_generated = False

        try:
            call = await earnings_repo.get_earnings_call(call_id)
            if call is None:
                errors.append(f"Earnings call {call_id} not found")
                await collection.update_one(
                    {"_id": ObjectId(call_id)},
                    {
                        "$set": {
                            "processing_status": "failed",
                            "processing_error": "Call not found",
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )
                return {
                    "call_id": call_id,
                    "guidance_extracted": 0,
                    "summary_generated": False,
                    "errors": errors,
                }

            transcript_text = call.transcript_text or ""
            if not transcript_text:
                errors.append("No transcript text available")
                await collection.update_one(
                    {"_id": ObjectId(call_id)},
                    {
                        "$set": {
                            "processing_status": "failed",
                            "processing_error": "No transcript text",
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )
                return {
                    "call_id": call_id,
                    "guidance_extracted": 0,
                    "summary_generated": False,
                    "errors": errors,
                }

            # Extract management guidance if requested
            if extract_guidance:
                guidance_items = EarningsService._extract_guidance_from_transcript(
                    transcript_text=transcript_text,
                    company_id=call.company_id,
                    ticker=call.ticker,
                    earnings_call_id=call.id,
                    fiscal_year=call.fiscal_year,
                    quarter=call.quarter,
                )
                for guidance_item in guidance_items:
                    try:
                        await earnings_repo.create_management_guidance(guidance_item)
                        guidance_extracted += 1
                    except Exception as exc:
                        logger.warning(
                            "Failed to create guidance: %s", exc
                        )
                        errors.append(f"Guidance creation failed: {exc}")

            # Generate earnings summary if requested
            if generate_summary:
                # Summary generation is rule-based — extract key figures
                # from transcript using pattern matching
                summary = EarningsService._generate_earnings_summary(
                    transcript_text=transcript_text,
                    company_id=call.company_id,
                    ticker=call.ticker,
                    fiscal_year=call.fiscal_year,
                    quarter=call.quarter,
                )
                summary_generated = True

                # Store summary in call metadata
                await collection.update_one(
                    {"_id": ObjectId(call_id)},
                    {
                        "$set": {
                            "metadata.summary": summary,
                            "is_processed": True,
                            "processing_status": "completed",
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )
            else:
                await collection.update_one(
                    {"_id": ObjectId(call_id)},
                    {
                        "$set": {
                            "is_processed": True,
                            "processing_status": "completed",
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )

        except Exception as exc:
            logger.error("Earnings call processing failed: %s", exc)
            errors.append(str(exc))
            await collection.update_one(
                {"_id": ObjectId(call_id)},
                {
                    "$set": {
                        "processing_status": "failed",
                        "processing_error": str(exc)[:500],
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )

        return {
            "call_id": call_id,
            "guidance_extracted": guidance_extracted,
            "summary_generated": summary_generated,
            "errors": errors,
        }

    # ------------------------------------------------------------------
    # Private helper methods
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_guidance_from_transcript(
        transcript_text: str,
        company_id: str,
        ticker: str,
        earnings_call_id: str,
        fiscal_year: Optional[int],
        quarter: Optional[int],
    ) -> List[Dict[str, Any]]:
        """Extract management guidance statements from transcript text.

        Uses rule-based pattern matching. Does NOT use the LLM for
        arithmetic or statement classification.
        """
        guidance_items: List[Dict[str, Any]] = []

        # Common guidance patterns
        patterns = [
            # Revenue guidance
            r"(?:revenue|sales|top line)\s+(?:will|is expected to|is projected to|should)\s+(.{0,100})",
            # Margin guidance
            r"(?:margin|operating margin|EBITDA margin)\s+(?:will|is expected to|is projected to|should)\s+(.{0,100})",
            # Growth guidance
            r"(?:growth|grow)\s+(?:will|is expected to|is projected to|should)\s+(.{0,100})",
            # Capex guidance
            r"(?:capex|capital expenditure|capital spending)\s+(?:will|is expected to|is projected to|should)\s+(.{0,100})",
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, transcript_text, re.IGNORECASE):
                statement = match.group(0).strip()
                context = match.group(1).strip() if match.lastgroup else statement

                # Determine guidance category
                category = "general"
                if re.search(r"revenue|sales|top line", statement, re.IGNORECASE):
                    category = "revenue"
                elif re.search(r"margin", statement, re.IGNORECASE):
                    category = "margin"
                elif re.search(r"growth|grow", statement, re.IGNORECASE):
                    category = "growth"
                elif re.search(r"capex|capital", statement, re.IGNORECASE):
                    category = "capex"

                # Check for numerical expectation
                is_numerical = bool(re.search(r"\d+[\.,]?\d*\s*%", statement))

                guidance_items.append({
                    "earnings_call_id": earnings_call_id,
                    "company_id": company_id,
                    "ticker": ticker,
                    "guidance_category": category,
                    "statement_text": statement[:500],
                    "statement_date": None,  # Would need call date
                    "expected_value": None,  # Would need NLP to extract
                    "expected_value_unit": "%" if is_numerical else None,
                    "target_period": None,
                    "conditions": None,
                    "is_explicit_numerical": is_numerical,
                    "is_conditional": bool(re.search(r"if|provided|assuming|subject to", statement, re.IGNORECASE)),
                    "is_aspirational": bool(re.search(r"aim|goal|target|aspire", statement, re.IGNORECASE)),
                    "source_document": "earnings_transcript",
                    "source_page": None,
                    "metadata": {
                        "extracted_from": "transcript_pattern_match",
                        "pattern_matched": pattern[:50],
                    },
                })

        # Deduplicate by statement text
        seen = set()
        unique_items = []
        for item in guidance_items:
            if item["statement_text"] not in seen:
                seen.add(item["statement_text"])
                unique_items.append(item)

        return unique_items

    @staticmethod
    def _generate_earnings_summary(
        transcript_text: str,
        company_id: str,
        ticker: str,
        fiscal_year: Optional[int],
        quarter: Optional[int],
    ) -> Dict[str, Any]:
        """Generate a rule-based earnings summary from transcript.

        Does NOT use the LLM. Extracts key figures using pattern matching.
        Clearly distinguishes facts from interpretations.
        """
        summary: Dict[str, Any] = {
            "company_id": company_id,
            "ticker": ticker,
            "fiscal_year": fiscal_year,
            "quarter": quarter,
            "summary_type": "rule_based",
            "key_figures": [],
            "key_statements": [],
            "risk_indicators": [],
            "data_quality": "rule_based_extraction",
        }

        # Extract revenue mentions
        revenue_matches = re.finditer(
            r"(?:revenue|sales|top line)\s+(?:of|was|were|at)\s+(?:INR\s*)?(\d[\d,]*(?:\.\d+)?)\s*(?:crore|Cr|billion|million)?",
            transcript_text,
            re.IGNORECASE,
        )
        for m in revenue_matches:
            summary["key_figures"].append({
                "metric": "revenue",
                "value": m.group(1),
                "unit": "INR_Cr",
                "source": "transcript_pattern_match",
            })

        # Extract net profit mentions
        profit_matches = re.finditer(
            r"(?:net profit|net income|profit after tax)\s+(?:of|was|were|at)\s+(?:INR\s*)?(\d[\d,]*(?:\.\d+)?)\s*(?:crore|Cr|billion|million)?",
            transcript_text,
            re.IGNORECASE,
        )
        for m in profit_matches:
            summary["key_figures"].append({
                "metric": "net_profit",
                "value": m.group(1),
                "unit": "INR_Cr",
                "source": "transcript_pattern_match",
            })

        # Extract risk keywords
        risk_keywords = [
            "risk", "challenge", "headwind", "concern", "volatility",
            "uncertainty", "pressure", "decline", "decrease",
        ]
        for keyword in risk_keywords:
            if re.search(rf"\b{keyword}\b", transcript_text, re.IGNORECASE):
                summary["risk_indicators"].append(keyword)

        # Deduplicate risk indicators
        summary["risk_indicators"] = list(set(summary["risk_indicators"]))

        # Add interpretation caveat
        summary["interpretation_caveat"] = (
            "This summary is generated from rule-based pattern matching "
            "of the transcript. It should be verified against the original "
            "document. Figures are not independently verified."
        )

        return summary
