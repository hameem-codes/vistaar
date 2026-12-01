"""KMZ / KML extractor using stdlib zipfile and ElementTree."""

from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from backend.extraction.base import ExtractionResult
from backend.extraction.candidates import is_chainage_label
from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.inventory.models import DatasetFileRecord
from backend.provenance.models import SourceLocator

_GEOMETRY_TAGS = ("Point", "LineString", "Polygon", "MultiGeometry")


def _parse_coordinates(coord_text: str | None) -> list[list[float]]:
    """Parse KML coordinate tuples into [[lon, lat, (alt)], ...]."""
    if not coord_text:
        return []
    coords: list[list[float]] = []
    for token in coord_text.strip().split():
        parts = token.split(",")
        if len(parts) >= 2:
            try:
                vals = [float(parts[0]), float(parts[1])]
                if len(parts) >= 3:
                    vals.append(float(parts[2]))
                coords.append(vals)
            except ValueError:
                continue
    return coords


class KmzExtractor:
    """Extracts KML placemarks, geometry types, coordinates, and chainage labels."""

    def extract(
        self,
        file_path: Path,
        file_record: DatasetFileRecord,
        document_id: str,
    ) -> ExtractionResult:
        records: list[ExtractedRecord] = []
        warnings: list[str] = []

        if not file_path.exists() or file_path.stat().st_size == 0:
            return ExtractionResult(
                status=ExtractionStatus.EMPTY,
                warnings=["File is missing or zero bytes."],
                error_message="Empty or missing KMZ file.",
            )

        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
                if not kml_names:
                    return ExtractionResult(
                        status=ExtractionStatus.ERROR,
                        error_message="KMZ archive does not contain any .kml files.",
                    )

                records.append(
                    ExtractedRecord(
                        document_id=document_id,
                        file_name=file_record.file_name,
                        relative_path=file_record.relative_path,
                        file_format=file_record.format,
                        reference="metadata",
                        content={"archive_entries": zf.namelist(), "kml_files": kml_names},
                        content_type=ContentType.DOCUMENT_METADATA,
                        extraction_method="zipfile_kml_inspection",
                        confidence=None,
                        extraction_status=ExtractionStatus.SUCCESS,
                        source_locator=SourceLocator(),
                    )
                )

                placemark_total = 0
                for kml_name in kml_names:
                    raw_xml = zf.read(kml_name)
                    try:
                        root = ET.fromstring(raw_xml)
                    except ET.ParseError as xml_exc:
                        return ExtractionResult(
                            status=ExtractionStatus.ERROR,
                            records=records,
                            error_message=f"Malformed KML '{kml_name}': {xml_exc}",
                        )

                    for pm_idx, pm in enumerate(root.findall(".//{*}Placemark"), 1):
                        placemark_total += 1
                        name_el = pm.find("./{*}name")
                        pm_name = name_el.text.strip() if name_el is not None and name_el.text else ""

                        geom_types: list[str] = []
                        for elem in pm.iter():
                            tag = elem.tag.split("}")[-1]
                            if tag in _GEOMETRY_TAGS and tag not in geom_types:
                                geom_types.append(tag)

                        coord_lists = [
                            _parse_coordinates(cel.text)
                            for cel in pm.findall(".//{*}coordinates")
                        ]
                        coord_lists = [c for c in coord_lists if c]
                        vertex_count = sum(len(c) for c in coord_lists)
                        chainage_label = pm_name if is_chainage_label(pm_name) else None

                        records.append(
                            ExtractedRecord(
                                document_id=document_id,
                                file_name=file_record.file_name,
                                relative_path=file_record.relative_path,
                                file_format=file_record.format,
                                reference=f"{kml_name}:placemark:{pm_idx}",
                                content={
                                    "placemark_name": pm_name,
                                    "chainage_label": chainage_label,
                                    "geometry_types": geom_types,
                                    "vertex_count": vertex_count,
                                    "coordinates": coord_lists,
                                },
                                content_type=ContentType.PLACEMARK,
                                extraction_method="kml_xml_parser",
                                confidence=None,
                                extraction_status=ExtractionStatus.SUCCESS,
                                source_locator=SourceLocator(
                                    kml_file=kml_name,
                                    placemark_index=pm_idx,
                                    placemark_name=pm_name or None,
                                ),
                            )
                        )

                if placemark_total == 0:
                    warnings.append("KML contained 0 Placemark elements.")
                    return ExtractionResult(
                        status=ExtractionStatus.EMPTY,
                        records=records,
                        warnings=warnings,
                    )

                return ExtractionResult(
                    status=ExtractionStatus.SUCCESS,
                    records=records,
                    warnings=warnings,
                )
        except zipfile.BadZipFile as zip_exc:
            return ExtractionResult(
                status=ExtractionStatus.ERROR,
                error_message=f"Invalid or corrupted KMZ archive: {zip_exc}",
            )
