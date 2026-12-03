"""Regression tests for BQ002 Duplicate BOQ Items."""

from backend.inventory.models import DocumentFormat
from backend.normalization.models import BoqItem, DocumentReference
from backend.provenance.models import SourceLocator
from backend.validation import ValidationContext
from backend.validation.rules.boq_rules import Bq002DuplicateBoqItemsRule


def _ref(cell: str = "A1") -> DocumentReference:
    return DocumentReference(
        document_id="boq.xlsx",
        file_name="boq.xlsx",
        relative_path="boq.xlsx",
        file_format=DocumentFormat.XLSX,
        reference=f"sheet:Abs!{cell}",
        source_locator=SourceLocator(sheet="Abs", cell=cell),
    )


def test_bq002_detects_genuine_duplicate() -> None:
    rule = Bq002DuplicateBoqItemsRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="b1",
                item_code="2.01",
                item_description="Clearing and grubbing road land",
                section_name="Site Clearance",
                unit="ha",
                quantity=10.0,
                rate=5000.0,
                amount=50000.0,
                source_refs=[_ref("A2")],
            ),
            BoqItem(
                boq_id="b2",
                item_code="2.01",
                item_description="Clearing and grubbing road land",
                section_name="Site Clearance",
                unit="ha",
                quantity=10.0,
                rate=5000.0,
                amount=50000.0,
                source_refs=[_ref("A3")],
            ),
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert len(res.findings) == 1


def test_bq002_skips_different_item_codes_or_quantities() -> None:
    rule = Bq002DuplicateBoqItemsRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="hb1",
                item_code="3.01a",
                item_description="Embankment construction height band",
                section_name="Earthwork",
                unit="cum",
                quantity=1200.0,
                rate=150.0,
                amount=180000.0,
                source_refs=[_ref("A4")],
            ),
            BoqItem(
                boq_id="hb2",
                item_code="3.01b",
                item_description="Embankment construction height band",
                section_name="Earthwork",
                unit="cum",
                quantity=2400.0,
                rate=150.0,
                amount=360000.0,
                source_refs=[_ref("A5")],
            ),
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert res.findings == []


def test_bq002_skips_numeric_height_bands_and_summary_headings() -> None:
    rule = Bq002DuplicateBoqItemsRule()
    ctx = ValidationContext(
        boq_items=[
            BoqItem(
                boq_id="hb_n1",
                item_description="1.50",
                section_name="MES Retaining wall.",
                source_refs=[_ref("A10")],
            ),
            BoqItem(
                boq_id="hb_n2",
                item_description="1.50",
                section_name="MES Retaining wall.",
                source_refs=[_ref("A11")],
            ),
            BoqItem(
                boq_id="pptx_1",
                item_description="Sub-Total",
                section_name="unspecified",
                source_refs=[_ref("A12")],
            ),
            BoqItem(
                boq_id="pptx_2",
                item_description="Sub-Total",
                section_name="unspecified",
                source_refs=[_ref("A13")],
            ),
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert res.findings == []
