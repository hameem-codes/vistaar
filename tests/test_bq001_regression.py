"""Regression tests for BQ001 Quantity × Rate arithmetic and false-positive guards."""

from backend.inventory.models import DocumentFormat
from backend.normalization.models import BoqItem, DocumentReference
from backend.provenance.models import SourceLocator
from backend.validation import ValidationContext
from backend.validation.rules.boq_rules import Bq001QuantityRateArithmeticRule


def _ref() -> DocumentReference:
    return DocumentReference(
        document_id="boq.xlsx",
        file_name="boq.xlsx",
        relative_path="boq.xlsx",
        file_format=DocumentFormat.XLSX,
        reference="sheet:Abs!A1",
        source_locator=SourceLocator(sheet="Abs", cell="A1"),
    )


def test_bq001_valid_arithmetic_passes() -> None:
    rule = Bq001QuantityRateArithmeticRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="b1",
                item_description="Earthwork in excavation",
                unit="cum",
                quantity=100.0,
                rate=250.0,
                amount=25000.0,
                source_refs=[_ref()],
            )
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert res.findings == []


def test_bq001_detects_real_arithmetic_mismatch() -> None:
    rule = Bq001QuantityRateArithmeticRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="b2",
                item_description="Granular Sub Base",
                unit="cum",
                quantity=100.0,
                rate=500.0,
                amount=40000.0,
                source_refs=[_ref()],
            )
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert len(res.findings) == 1
    assert res.findings[0].finding_id == "BQ001_b2"


def test_bq001_skips_column_index_and_header_rows() -> None:
    rule = Bq001QuantityRateArithmeticRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="col_idx",
                item_description="4",
                quantity=3.0,
                rate=4.0,
                amount=5.0,
                source_refs=[_ref()],
            ),
            BoqItem(
                boq_id="hdr_row",
                item_description="Description",
                quantity=1.0,
                rate=2.0,
                amount=3.0,
                source_refs=[_ref()],
            ),
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "skipped"
    assert res.findings == []
