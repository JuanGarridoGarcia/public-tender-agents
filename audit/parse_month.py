"""Turn one monthly PLACSP file into one JSON line per entry.

Usage: python audit/parse_month.py 202611 ZIP_FOLDER ROWS_FOLDER

Every entry is kept, including the repeated versions of the same tender. Tax numbers of natural
persons are dropped: only company identifiers are written.
"""

import gzip
import io
import json
import os
import sys
import zipfile

from lxml import etree

ENTRY = "{http://www.w3.org/2005/Atom}entry"


def name(e):
    """Tag name without its namespace. The namespaces changed over the years, the names did not."""
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def child(e, *path):
    for n in path:
        if e is None:
            return None
        e = next((c for c in e if name(c) == n), None)
    return e


def children(e, n):
    return [c for c in e if name(c) == n] if e is not None else []


def text(e, *path):
    x = child(e, *path)
    return x.text.strip() if x is not None and x.text else None


def link(status, kind):
    return text(child(status, kind), "Attachment", "ExternalReference", "URI")


def company(identifier, scheme):
    """Keep the tax number only when it belongs to a company. Letters X, Y, Z, K, L and M are persons."""
    keep = (
        scheme == "NIF" and identifier and identifier[0].isalpha() and identifier[0] not in "XYZKLM"
    )
    return [identifier if keep else None, scheme]


def result(t):
    winners = []
    for party in children(t, "WinningParty"):
        for i in children(party, "PartyIdentification"):
            scheme = next((c.get("schemeName") for c in i if name(c) == "ID"), None)
            winners.append(company(text(i, "ID"), scheme))
    return dict(
        code=text(t, "ResultCode"),
        date=text(t, "AwardDate"),
        n=text(t, "ReceivedTenderQuantity"),
        lo=text(t, "LowerTenderAmount"),
        hi=text(t, "HigherTenderAmount"),
        abn=text(t, "AbnormallyLowTendersIndicator"),
        lot=text(t, "AwardedTenderedProject", "ProcurementProjectLotID"),
        net=text(t, "AwardedTenderedProject", "LegalMonetaryTotal", "TaxExclusiveAmount"),
        win=winners,
    )


def notices(status):
    out = []
    for v in children(status, "ValidNoticeInfo"):
        dates = [
            text(ref, "IssueDate")
            for place in children(v, "AdditionalPublicationStatus")
            for ref in children(place, "AdditionalPublicationDocumentReference")
        ]
        out.append([text(v, "NoticeTypeCode"), dates])
    return out


def weights(terms):
    """Weights of the award criteria, with their type and the first words of their description."""
    return [
        [
            text(c, "AwardingCriteriaTypeCode"),
            text(c, "AwardingCriteriaSubTypeCode"),
            text(c, "WeightNumeric"),
            (text(c, "Description") or "")[:80],
        ]
        for a in children(terms, "AwardingTerms")
        for c in children(a, "AwardingCriteria")
    ]


def record(entry):
    status = child(entry, "ContractFolderStatus")
    project = child(status, "ProcurementProject")
    process = child(status, "TenderingProcess")
    terms = child(status, "TenderingTerms")
    budget = child(project, "BudgetAmount")
    solvency = child(terms, "TendererQualificationRequest")
    duration = child(project, "PlannedPeriod", "DurationMeasure")
    return dict(
        id=text(entry, "id"),
        upd=text(entry, "updated"),
        st=text(status, "ContractFolderStatusCode"),
        exp=text(status, "ContractFolderID"),
        title=(text(project, "Name") or "")[:300],
        org=text(status, "LocatedContractingParty", "Party", "PartyName", "Name"),
        type=text(project, "TypeCode"),
        cpv=[
            c.text
            for r in children(project, "RequiredCommodityClassification")
            for c in children(r, "ItemClassificationCode")
        ],
        ev=text(budget, "EstimatedOverallContractAmount"),
        vat=text(budget, "TotalAmount"),
        net=text(budget, "TaxExclusiveAmount"),
        dur=[duration.text, duration.get("unitCode")] if duration is not None else None,
        end=text(project, "PlannedPeriod", "EndDate"),
        nuts=text(project, "RealizedLocation", "CountrySubentityCode"),
        proc=text(process, "ProcedureCode"),
        urg=text(process, "UrgencyCode"),
        dl=text(process, "TenderSubmissionDeadlinePeriod", "EndDate"),
        crit=weights(terms),
        solt=[
            (text(c, "Description") or "")[:400]
            for c in children(solvency, "TechnicalEvaluationCriteria")
        ],
        sole=[
            (text(c, "Description") or "")[:400]
            for c in children(solvency, "FinancialEvaluationCriteria")
        ],
        pcap=link(status, "LegalDocumentReference"),
        ppt=link(status, "TechnicalDocumentReference"),
        nadd=len(children(status, "AdditionalDocumentReference")),
        app=text(terms, "ReceivedAppealQuantity"),
        mods=len(children(status, "ContractModification")),
        lots=[
            [
                text(x, "ID"),
                text(x, "ProcurementProject", "BudgetAmount", "TaxExclusiveAmount"),
                text(
                    x,
                    "ProcurementProject",
                    "RequiredCommodityClassification",
                    "ItemClassificationCode",
                ),
                [c[2] for c in weights(child(x, "TenderingTerms"))],
            ]
            for x in children(status, "ProcurementProjectLot")
        ],
        res=[result(t) for t in children(status, "TenderResult")],
        iss=notices(status),
        link=next((c.get("href") for c in entry if name(c) == "link"), None),
    )


def entries(path):
    """Yield every entry of a monthly file, freeing the memory of the ones already read."""
    with zipfile.ZipFile(path) as z:
        for f in z.namelist():
            for _, e in etree.iterparse(io.BytesIO(z.read(f)), tag=ENTRY, huge_tree=True):
                yield e
                e.clear()
                while e.getprevious() is not None:
                    del e.getparent()[0]


def main(month, zips, rows):
    n = 0
    final = f"{rows}/{month}.jsonl.gz"
    with gzip.open(f"{final}.part", "wt", compresslevel=3) as out:
        for e in entries(f"{zips}/{month}.zip"):
            out.write(json.dumps(record(e), ensure_ascii=False) + "\n")
            n += 1
    os.replace(f"{final}.part", final)
    print(month, n)


if __name__ == "__main__":
    main(*sys.argv[1:4])
