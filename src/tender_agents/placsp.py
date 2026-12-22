"""Reads the monthly files of the Plataforma de Contratación del Sector Público.

A monthly file is a ZIP with many Atom files. Each entry is one version of the record of one
tender. Every version is kept, because the system has to know what was public on each date.

The time written in an entry is not enough for that: in September 2026 the platform sent old
entries again, with their old time and the new content (E-013). So each version also carries
`seen_at`, the time of the Atom file that brought it.
"""

import hashlib
import json
import re
import zipfile
import zlib
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

from tender_agents.personal_ids import find_personal_ids

Row = dict[str, Any]

# The tax number of an organisation. The ones of people start with a digit, K, L, M, X, Y or Z.
_ORGANISATION = re.compile(r"[A-HJNP-SUVW]\d{7}[\dA-J]")
_ZIP_END = 22  # bytes of the last record of a ZIP
_DOCUMENTS = {
    "LegalDocumentReference": "administrative",
    "TechnicalDocumentReference": "technical",
    "AdditionalDocumentReference": "additional",
}


class FileError(Exception):
    """A monthly file that cannot be trusted: nothing of it is loaded."""


def without_people(value: str | None) -> str | None:
    """A text without the tax numbers of people that somebody wrote in it."""
    value = value.strip() if value else ""
    for number in find_personal_ids(value):
        value = value.replace(number, "[personal number]")
    return value or None


def text(e: Element | None, path: str) -> str | None:
    return without_people(e.findtext(path)) if e is not None else None


def number(e: Element | None, path: str) -> float | None:
    value = text(e, path)
    try:
        return float(value) if value else None
    except ValueError:
        return None


def moment(value: str | None) -> str:
    """A time in UTC. The files mix summer and winter time."""
    if not value:
        raise FileError("a time is missing")
    try:
        when = datetime.fromisoformat(value)
    except ValueError as error:
        raise FileError(f"not a time: {value}") from error
    if when.tzinfo is None:
        raise FileError(f"a time without its zone: {value}")
    return when.astimezone(UTC).isoformat()


def tender_id(address: str | None) -> int:
    number = (address or "").rpartition("/")[2]
    if not number.isdigit():
        raise FileError(f"an entry without the number of its tender: {address!r}")
    return int(number)


def codes(e: Element | None) -> list[str]:
    path = "RequiredCommodityClassification/ItemClassificationCode"
    return [c.text.strip() for c in e.iterfind(path) if c.text] if e is not None else []


def criteria(terms: Element | None) -> list[Row]:
    if terms is None:
        return []
    return [
        {
            "type": text(c, "AwardingCriteriaTypeCode"),
            "subtype": text(c, "AwardingCriteriaSubTypeCode"),
            "weight": number(c, "WeightNumeric"),
            "description": text(c, "Description"),
        }
        for c in terms.iterfind("AwardingTerms/AwardingCriteria")
    ]


def solvency(terms: Element | None, kind: str) -> list[str]:
    path = f"TendererQualificationRequest/{kind}EvaluationCriteria"
    found = terms.iterfind(path) if terms is not None else ()
    return [d for c in found if (d := text(c, "Description"))]


def winners(result: Element) -> list[Row]:
    """Who won. The number and the name are kept for organisations only, never for people."""
    out: list[Row] = []
    for party in result.iterfind("WinningParty"):
        ids = party.findall("PartyIdentification/ID")
        # Two thirds of the numbers labelled as "other" are normal ones of companies.
        numbers = [re.sub(r"[\s.-]", "", i.text or "").upper() for i in ids]
        nif = next((n for n in numbers if _ORGANISATION.fullmatch(n)), None)
        out.append(
            {
                "nif": nif,
                "name": text(party, "PartyName/Name") if nif else None,
                "scheme": ids[0].get("schemeName") if ids else None,
            }
        )
    return out


def project(e: Element | None) -> Row:
    """What a tender and a lot have in common."""
    return {
        "title": text(e, "Name"),
        "cpv": codes(e),
        "budget": number(e, "BudgetAmount/TaxExclusiveAmount"),
        "region": text(e, "RealizedLocation/CountrySubentityCode"),
    }


def read_entry(entry: Element) -> dict[str, list[Row]]:
    """One version of a tender, split in tables. `entry` has no namespaces."""
    status = entry.find("ContractFolderStatus")
    if status is None:
        raise FileError("an entry without a tender")
    work, terms = status.find("ProcurementProject"), status.find("TenderingTerms")
    process, party = status.find("TenderingProcess"), status.find("LocatedContractingParty")
    length = work.find("PlannedPeriod/DurationMeasure") if work is not None else None
    buyer = {
        i.get("schemeName"): without_people(i.text)
        for i in (party.iterfind("Party/PartyIdentification/ID") if party is not None else ())
    }
    version = {
        "state": text(status, "ContractFolderStatusCode"),
        "file_number": text(status, "ContractFolderID"),
        **project(work),
        "contract_type": text(work, "TypeCode"),
        "contract_subtype": text(work, "SubTypeCode"),
        "estimated_value": number(work, "BudgetAmount/EstimatedOverallContractAmount"),
        "duration": number(work, "PlannedPeriod/DurationMeasure"),
        "duration_unit": length.get("unitCode") if length is not None else None,
        "start_date": text(work, "PlannedPeriod/StartDate"),
        "end_date": text(work, "PlannedPeriod/EndDate"),
        "buyer_name": text(party, "Party/PartyName/Name"),
        "buyer_dir3": buyer.get("DIR3"),
        "buyer_nif": buyer.get("NIF"),
        "buyer_type": text(party, "ContractingPartyTypeCode"),
        "procedure": text(process, "ProcedureCode"),
        # 3 and 4 are contracts under a framework agreement or a dynamic system, whose own
        # competition can be none. Since February 2024 the procedure does not tell them apart.
        "system": text(process, "ContractingSystemCode"),
        "over_threshold": text(process, "OverThresholdIndicator"),
        "legislation": text(terms, "ProcurementNationalLegislationCode"),
        "funding": text(terms, "FundingProgramCode"),
        "urgency": text(process, "UrgencyCode"),
        "deadline_date": text(process, "TenderSubmissionDeadlinePeriod/EndDate"),
        "deadline_time": text(process, "TenderSubmissionDeadlinePeriod/EndTime"),
        "criteria": criteria(terms),
        "technical_solvency": solvency(terms, "Technical"),
        "financial_solvency": solvency(terms, "Financial"),
        "appeals": number(terms, "ReceivedAppealQuantity"),
        "modifications": len(status.findall("ContractModification")),
        "link": next((x.get("href") for x in entry.iterfind("link")), None),
    }
    lots = [
        {
            "lot": text(x, "ID"),
            **project(x.find("ProcurementProject")),
            "criteria": criteria(x.find("TenderingTerms")),
        }
        for x in status.iterfind("ProcurementProjectLot")
    ]
    results = [
        {
            "lots": [i.text.strip() for i in t.iterfind(".//ProcurementProjectLotID") if i.text],
            "code": text(t, "ResultCode"),
            "award_date": text(t, "AwardDate"),
            "bids": number(t, "ReceivedTenderQuantity"),
            "lowest_bid": number(t, "LowerTenderAmount"),
            "highest_bid": number(t, "HigherTenderAmount"),
            "price": number(t, "AwardedTenderedProject/LegalMonetaryTotal/TaxExclusiveAmount"),
            "winners": winners(t),
        }
        for t in status.iterfind("TenderResult")
    ]
    documents = [
        {
            "kind": kind,
            "name": text(d, "ID"),
            "address": text(d, "Attachment/ExternalReference/URI"),
            "hash": text(d, "Attachment/ExternalReference/DocumentHash"),
        }
        for tag, kind in _DOCUMENTS.items()
        for d in status.iterfind(tag)
    ]
    notices = [
        {
            "type": text(v, "NoticeTypeCode"),
            "date": text(r, "IssueDate"),
            "medium": text(p, "PublicationMediaName"),
        }
        for v in status.iterfind("ValidNoticeInfo")
        for p in v.iterfind("AdditionalPublicationStatus")
        for r in p.iterfind("AdditionalPublicationDocumentReference")
    ]
    return {
        "versions": [version],
        "lots": lots,
        "results": results,
        "documents": documents,
        "notices": notices,
    }


def read_atom(data: bytes) -> Iterator[dict[str, list[Row]]]:
    # The parser refuses the known attacks with entities (expat 2.4.1 or later).
    root = ElementTree.fromstring(data)  # noqa: S314
    for e in root.iter():
        e.tag = e.tag.rpartition("}")[2]
    seen_at = moment(text(root, "updated"))
    for gone in root.iterfind("deleted-entry"):
        row = {
            "tender": tender_id(gone.get("ref")),
            "deleted_at": moment(gone.get("when")),
            "seen_at": seen_at,
        }
        yield {"deletions": [row]}
    for entry in root.iterfind("entry"):
        tables = read_entry(entry)
        content = json.dumps(tables, sort_keys=True, ensure_ascii=False).encode()
        key = {
            "tender": tender_id(text(entry, "id")),
            "updated": moment(text(entry, "updated")),
            "seen_at": seen_at,
            "content": hashlib.sha256(content).hexdigest()[:16],
        }
        yield {
            table: [{**key, "position": n, **row} for n, row in enumerate(rows)]
            for table, rows in tables.items()
        }


def atom_files(path: Path) -> Iterator[bytes]:
    """The Atom files inside a monthly file. If it is cut or damaged anywhere, FileError."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            # A damaged index can hide files without any other sign (E-015).
            if len(names) != _files_announced(path):
                raise FileError(f"the index of {path.name} is damaged")
            for name in names:
                yield z.read(name)
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError, RuntimeError) as error:
        raise FileError(f"{path.name} is damaged: {error}") from error


def _files_announced(path: Path) -> int:
    """How many files the ZIP says it has, in the record at its end."""
    with path.open("rb") as f:
        f.seek(-_ZIP_END, 2)
        return int.from_bytes(f.read(_ZIP_END)[10:12], "little")


def read_month(path: Path) -> Iterator[dict[str, list[Row]]]:
    """Every entry of a monthly file."""
    for data in atom_files(path):
        try:
            yield from read_atom(data)
        except ElementTree.ParseError as error:
            raise FileError(f"{path.name} has a broken page: {error}") from error
