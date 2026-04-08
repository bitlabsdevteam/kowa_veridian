"""Tests for LangGraph orchestrator pipeline — Task 7.

Tests the state schema, individual node functions, graph wiring,
and end-to-end pipeline flow for each document type.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# --- State Schema ---


class TestVERIDIANState:
    def test_state_has_required_fields(self):
        from veridian.orchestrator.state import VERIDIANState

        state: VERIDIANState = {
            "document_id": str(uuid.uuid4()),
            "s3_bucket": "test-bucket",
            "s3_key": "uploads/test.jpg",
            "document_type": "tally_sheet",
            "extraction_result": None,
            "extraction_confidence": None,
            "extraction_attempts": 0,
            "validation_passed": None,
            "validation_errors": None,
            "match_status": None,
            "match_details": None,
            "requires_hitl": False,
            "hitl_reason": None,
            "pipeline_status": "running",
            "error": None,
        }
        assert state["document_id"] is not None
        assert state["pipeline_status"] == "running"


# --- Node Functions ---


class TestExtractNode:
    @pytest.mark.asyncio
    async def test_extract_node_populates_extraction_result(self):
        from veridian.orchestrator.nodes import extract_node

        state = {
            "document_id": str(uuid.uuid4()),
            "s3_bucket": "bucket",
            "s3_key": "key.jpg",
            "document_type": "tally_sheet",
            "extraction_result": None,
            "extraction_confidence": None,
            "extraction_attempts": 0,
        }

        mock_extraction = MagicMock()
        mock_extraction.extract = MagicMock(return_value={
            "document_type": "tally_sheet",
            "gross_weight_kg": 1520.0,
            "tare_weight_kg": 220.0,
            "net_weight_kg": 1300.0,
            "confidence_scores": {"gross_weight_kg": 0.95, "net_weight_kg": 0.90},
        })

        with patch("veridian.orchestrator.nodes._get_extraction_service", return_value=mock_extraction):
            result = await extract_node(state)

        assert result["extraction_result"]["gross_weight_kg"] == 1520.0
        assert result["extraction_confidence"] == {"gross_weight_kg": 0.95, "net_weight_kg": 0.90}
        assert result["extraction_attempts"] == 1


class TestConfidenceCheckNode:
    @pytest.mark.asyncio
    async def test_high_confidence_no_hitl(self):
        from veridian.orchestrator.nodes import confidence_check_node

        state = {
            "extraction_confidence": {"date": 0.95, "supplier_name": 0.92, "weight": 0.88},
            "requires_hitl": False,
            "hitl_reason": None,
        }
        result = await confidence_check_node(state)
        assert result["requires_hitl"] is False

    @pytest.mark.asyncio
    async def test_low_confidence_triggers_hitl(self):
        from veridian.orchestrator.nodes import confidence_check_node

        state = {
            "extraction_confidence": {"date": 0.95, "supplier_code": 0.55, "vehicle": 0.40},
            "requires_hitl": False,
            "hitl_reason": None,
        }
        result = await confidence_check_node(state)
        assert result["requires_hitl"] is True
        assert result["hitl_reason"] is not None
        assert "supplier_code" in result["hitl_reason"] or "vehicle" in result["hitl_reason"]


class TestValidateNode:
    @pytest.mark.asyncio
    async def test_validate_node_tally_passes(self):
        from veridian.orchestrator.nodes import validate_node

        state = {
            "document_type": "tally_sheet",
            "extraction_result": {
                "gross_weight_kg": 1520.0,
                "tare_weight_kg": 220.0,
                "net_weight_kg": 1300.0,
            },
            "validation_passed": None,
            "validation_errors": None,
        }
        result = await validate_node(state)
        assert result["validation_passed"] is True
        assert result["validation_errors"] == []

    @pytest.mark.asyncio
    async def test_validate_node_tally_fails(self):
        from veridian.orchestrator.nodes import validate_node

        state = {
            "document_type": "tally_sheet",
            "extraction_result": {
                "gross_weight_kg": 1520.0,
                "tare_weight_kg": 220.0,
                "net_weight_kg": 999.0,  # Wrong
            },
            "validation_passed": None,
            "validation_errors": None,
        }
        result = await validate_node(state)
        assert result["validation_passed"] is False
        assert len(result["validation_errors"]) > 0


class TestStoreNode:
    @pytest.mark.asyncio
    async def test_store_node_tally_sheet(self):
        from veridian.orchestrator.nodes import store_node

        doc_id = str(uuid.uuid4())
        state = {
            "document_id": doc_id,
            "document_type": "tally_sheet",
            "extraction_result": {
                "date": "2026-03-28",
                "supplier_name": "テスト株式会社",
                "material_type": "HDPE",
                "material_form": "カタマリ",
                "gross_weight_kg": 1520.0,
                "tare_weight_kg": 220.0,
                "net_weight_kg": 1300.0,
                "confidence_scores": {"date": 0.95},
            },
            "extraction_confidence": {"date": 0.95},
            "validation_passed": True,
            "validation_errors": [],
        }

        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        with patch("veridian.orchestrator.nodes._get_db_session", return_value=mock_db):
            result = await store_node(state)

        mock_db.add.assert_called_once()
        assert result.get("pipeline_status") is None or result.get("pipeline_status") != "failed"

    @pytest.mark.asyncio
    async def test_store_node_invoice(self):
        from veridian.orchestrator.nodes import store_node

        state = {
            "document_id": str(uuid.uuid4()),
            "document_type": "invoice",
            "extraction_result": {
                "invoice_number": "INV-001",
                "invoice_date": "2026-03-31",
                "billing_period_start": "2026-03-01",
                "billing_period_end": "2026-03-31",
                "supplier_name": "テスト株式会社",
                "line_items": [
                    {"material_type": "HDPE", "quantity_kg": 5200, "unit_price_jpy": 45, "amount_jpy": 234000},
                ],
                "subtotal_jpy": 234000,
                "tax_rate": 0.10,
                "tax_amount_jpy": 23400,
                "total_jpy": 257400,
                "confidence_scores": {"invoice_number": 0.97},
            },
            "extraction_confidence": {"invoice_number": 0.97},
            "validation_passed": True,
            "validation_errors": [],
        }

        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        with patch("veridian.orchestrator.nodes._get_db_session", return_value=mock_db):
            result = await store_node(state)

        # Invoice + line items should be added
        assert mock_db.add.call_count >= 1


class TestMatchNode:
    @pytest.mark.asyncio
    async def test_match_node_calls_matching_service(self):
        from veridian.orchestrator.nodes import match_node

        state = {
            "document_id": str(uuid.uuid4()),
            "document_type": "invoice",
            "match_status": None,
            "match_details": None,
        }

        mock_match_result = MagicMock()
        mock_match_result.status = "full_match"
        mock_match_result.weight_comparison = {"within_tolerance": True}
        mock_match_result.matched_tally_ids = [uuid.uuid4()]
        mock_match_result.discrepancies = []

        mock_service = MagicMock()
        mock_service.match = AsyncMock(return_value=mock_match_result)

        mock_db = AsyncMock()
        with patch("veridian.orchestrator.nodes._get_matching_service", return_value=mock_service), \
             patch("veridian.orchestrator.nodes._get_invoice_for_match", new_callable=AsyncMock) as mock_get_inv, \
             patch("veridian.orchestrator.nodes._get_db_session", return_value=mock_db):
            mock_get_inv.return_value = MagicMock()
            result = await match_node(state)

        assert result["match_status"] == "full_match"


# --- Graph Build ---


class TestGraphBuild:
    def test_build_graph_returns_compiled_graph(self):
        from veridian.orchestrator.graph import build_graph

        graph = build_graph()
        assert graph is not None

    def test_graph_has_expected_nodes(self):
        from veridian.orchestrator.graph import build_graph

        graph = build_graph()
        # The compiled graph should be invocable
        assert hasattr(graph, "ainvoke")


# --- End-to-End Pipeline Flow ---


class TestPipelineFlow:
    @pytest.mark.asyncio
    async def test_tally_sheet_reaches_completed(self):
        """Tally sheet pipeline: extract → confidence → validate → store → END."""
        from veridian.orchestrator.graph import build_graph

        initial_state = {
            "document_id": str(uuid.uuid4()),
            "s3_bucket": "test-bucket",
            "s3_key": "uploads/tally_001.jpg",
            "document_type": "tally_sheet",
            "extraction_result": None,
            "extraction_confidence": None,
            "extraction_attempts": 0,
            "validation_passed": None,
            "validation_errors": None,
            "match_status": None,
            "match_details": None,
            "requires_hitl": False,
            "hitl_reason": None,
            "pipeline_status": "running",
            "error": None,
        }

        mock_extraction = MagicMock()
        mock_extraction.extract = MagicMock(return_value={
            "document_type": "tally_sheet",
            "gross_weight_kg": 1520.0,
            "tare_weight_kg": 220.0,
            "net_weight_kg": 1300.0,
            "confidence_scores": {"gross_weight_kg": 0.95, "tare_weight_kg": 0.93, "net_weight_kg": 0.91},
        })

        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        with patch("veridian.orchestrator.nodes._get_extraction_service", return_value=mock_extraction), \
             patch("veridian.orchestrator.nodes._get_db_session", return_value=mock_db):
            graph = build_graph()
            final_state = await graph.ainvoke(initial_state)

        assert final_state["extraction_result"] is not None
        assert final_state["validation_passed"] is True
        assert final_state["pipeline_status"] == "completed"
        # Tally sheets should NOT go through matching
        assert final_state["match_status"] is None

    @pytest.mark.asyncio
    async def test_invoice_reaches_completed_with_match(self):
        """Invoice pipeline: extract → confidence → validate → store → match → END."""
        from veridian.orchestrator.graph import build_graph

        initial_state = {
            "document_id": str(uuid.uuid4()),
            "s3_bucket": "test-bucket",
            "s3_key": "uploads/invoice_001.pdf",
            "document_type": "invoice",
            "extraction_result": None,
            "extraction_confidence": None,
            "extraction_attempts": 0,
            "validation_passed": None,
            "validation_errors": None,
            "match_status": None,
            "match_details": None,
            "requires_hitl": False,
            "hitl_reason": None,
            "pipeline_status": "running",
            "error": None,
        }

        mock_extraction = MagicMock()
        mock_extraction.extract = MagicMock(return_value={
            "document_type": "invoice",
            "invoice_number": "INV-001",
            "invoice_date": "2026-03-31",
            "billing_period_start": "2026-03-01",
            "billing_period_end": "2026-03-31",
            "supplier_name": "テスト",
            "line_items": [
                {"material_type": "HDPE", "quantity_kg": 5200, "unit_price_jpy": 45, "amount_jpy": 234000},
            ],
            "subtotal_jpy": 234000,
            "tax_rate": 0.10,
            "tax_amount_jpy": 23400,
            "total_jpy": 257400,
            "confidence_scores": {"invoice_number": 0.97, "total_jpy": 0.96},
        })

        mock_db = AsyncMock()
        mock_db.add = MagicMock()

        mock_match_result = MagicMock()
        mock_match_result.status = "no_match"
        mock_match_result.weight_comparison = {"within_tolerance": False}
        mock_match_result.matched_tally_ids = []
        mock_match_result.discrepancies = ["No matching tally sheets"]

        mock_matching = MagicMock()
        mock_matching.match = AsyncMock(return_value=mock_match_result)

        with patch("veridian.orchestrator.nodes._get_extraction_service", return_value=mock_extraction), \
             patch("veridian.orchestrator.nodes._get_db_session", return_value=mock_db), \
             patch("veridian.orchestrator.nodes._get_matching_service", return_value=mock_matching), \
             patch("veridian.orchestrator.nodes._get_invoice_for_match", new_callable=AsyncMock) as mock_inv:
            mock_inv.return_value = MagicMock()
            graph = build_graph()
            final_state = await graph.ainvoke(initial_state)

        assert final_state["extraction_result"] is not None
        assert final_state["validation_passed"] is True
        assert final_state["match_status"] == "no_match"
        assert final_state["pipeline_status"] == "completed"
