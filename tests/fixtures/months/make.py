"""Cuts the excerpt of real monthly files that the tests use.

Usage: python tests/fixtures/months/make.py ORIGINALS ORIGINALS_OF_THE_REGIONS

The records are copied letter by letter, except for the contact persons, which are taken out.
"""

import re
import sys
import zipfile
from pathlib import Path

NAME = "licitacionesPerfilesContratanteCompleto3"
# Month, Atom file and the tenders taken from it. The reason of each one is in ../README.md.
TAKEN = [
    ("202609", f"{NAME}_20260901_201332.atom", ["20139733", "19994393"]),
    ("202609", f"{NAME}_20260923_211008_20.atom", ["20139733"]),
    ("202609", f"{NAME}.atom", ["20593407"]),
    ("202610", f"{NAME}_20261001_201704_4.atom", ["20593407"]),
    # One tender with each strange value, and two that only look strange (T2.8).
    ("202603", f"{NAME}_20260302_190552.atom", ["18848840"]),
    ("202603", f"{NAME}_20260318_190616_4.atom", ["18670405"]),
    ("202607", f"{NAME}_20260703_204842_4.atom", ["19058758"]),
    ("202610", f"{NAME}_20261008_204637_13.atom", ["20050284"]),
    ("202610", f"{NAME}_20261016_201839_4.atom", ["19763494"]),
    ("202610", f"{NAME}_20261026_201951_1.atom", ["20779925"]),
    ("202611", f"{NAME}_20261104_201815_2.atom", ["20836596"]),
    ("202611", f"{NAME}_20261104_201815_6.atom", ["20827688"]),
    ("202611", f"{NAME}_20261109_201600_2.atom", ["18570993"]),
    ("202611", f"{NAME}_20261110_201855_1.atom", ["20877030"]),
    ("202611", f"{NAME}_20261110_201855_2.atom", ["20877184"]),
    ("202611", f"{NAME}_20261110_201855_4.atom", ["20877496"]),
    ("202611", f"{NAME}_20261112_201831_5.atom", ["20897341"]),
    ("202611", f"{NAME}_20261117_203011_3.atom", ["20934721"]),
    ("202611", f"{NAME}_20261127_201859_3.atom", ["20611690"]),
]
# The life of twelve tenders, to ask what was known at each moment. They are in the folder `past`.
PAST = [
    ("202006", f"{NAME}_20200724_223932_10.atom", ["5603539"]),
    ("202011", f"{NAME}_20201119_163503.atom", ["5603539"]),
    ("202102", f"{NAME}_20210201_150016.atom", ["6960404"]),
    ("202103", f"{NAME}_20210309_165226.atom", ["6960404"]),
    ("202103", f"{NAME}_20210312_194638_1.atom", ["6960404"]),
    ("202106", f"{NAME}_20210621_220229_2.atom", ["7750536"]),
    ("202106", f"{NAME}_20210622_150037_1.atom", ["7750536"]),
    ("202201", f"{NAME}_20220119_150036.atom", ["9105488"]),
    ("202202", f"{NAME}_20220214_150022_1.atom", ["9297953"]),
    ("202202", f"{NAME}_20220215_192430.atom", ["9297953"]),
    ("202203", f"{NAME}_20220317_150024_2.atom", ["9105488"]),
    ("202204", f"{NAME}_20220413_151733_2.atom", ["9297953"]),
    ("202207", f"{NAME}_20220723_162556.atom", ["10875879"]),
    ("202601", f"{NAME}_20260113_190539_4.atom", ["18812355"]),
    ("202601", f"{NAME}_20260119_190607_2.atom", ["18849016"]),
    ("202601", f"{NAME}_20260119_190607_4.atom", ["18812355"]),
    ("202601", f"{NAME}_20260126_190520_1.atom", ["18812355"]),
    ("202602", f"{NAME}_20260216_190514_4.atom", ["18849016"]),
    ("202602", f"{NAME}_20260217_190517_1.atom", ["18849016"]),
    ("202606", f"{NAME}_20260630_204120.atom", ["19957503"]),
    ("202607", f"{NAME}_20260701_203440_5.atom", ["19957503", "19965524"]),
    ("202609", f"{NAME}_20260914_204452_10.atom", ["20417387"]),
    ("202609", f"{NAME}_20260923_092741.atom", ["20417387"]),
    ("202609", f"{NAME}_20260923_211008_1.atom", ["20417387"]),
    ("202609", f"{NAME}_20260928_205533_15.atom", ["20417387"]),
    ("202610", f"{NAME}_20261016_201839_1.atom", ["20697652"]),
    ("202610", f"{NAME}_20261016_201839_5.atom", ["20697652"]),
]
# Awards that are easy to count wrong for a company. They are in the folder `company`.
REGIONS = "PlataformasAgregadasSinMenores"
COMPANY = [
    ("201812", f"{REGIONS}_20181218_031330_1.atom", ["2354200"]),
    ("201901", f"{REGIONS}_20190108_030708.atom", ["2016989"]),
    ("201904", f"{REGIONS}_20190405_030820.atom", ["2354200"]),
    ("201910", f"{NAME}_20200704_214144_7.atom", ["4064941"]),
    ("202003", f"{NAME}_20200721_225545_1.atom", ["5514369"]),
    ("202203", f"{REGIONS}_20220326_030804.atom", ["9595502"]),
    ("202312", f"{NAME}_20231213_185411_6.atom", ["13426955"]),
    ("202401", f"{REGIONS}_20240124_040040.atom", ["9595502"]),
    ("202405", f"{REGIONS}_20240518_040044.atom", ["14481764"]),
    ("202407", f"{NAME}_20240704_180513_2.atom", ["4475989"]),
    ("202408", f"{REGIONS}_20240807_040012.atom", ["14481764"]),
    ("202408", f"{NAME}_20240829_175326.atom", ["15025993"]),
    ("202505", f"{NAME}_20250519_182426_3.atom", ["17303985"]),
    ("202509", f"{NAME}_20250922_182547.atom", ["17494259"]),
    ("202510", f"{NAME}_20251024_184707_20.atom", ["17494259"]),
    ("202604", f"{NAME}_20260420_201724_4.atom", ["17303985"]),
    ("202605", f"{NAME}_20260506_201645.atom", ["17303985"]),
    ("202608", f"{NAME}_20260803_215634_13.atom", ["19579405"]),
]
# Tenders of the same buyers, to find the earlier contract. They are in the folder `exploration`.
EXPLORATION = [
    ("202311", f"{NAME}_20231114_175800_2.atom", ["13689318"]),
    ("202401", f"{NAME}_20240108_174809_3.atom", ["13689318"]),
    ("202409", f"{NAME}_20240917_181724_2.atom", ["15667375"]),
    ("202409", f"{NAME}_20240919_181010_2.atom", ["15667375"]),
    ("202411", f"{NAME}_20241109_123957_1.atom", ["15667375"]),
    ("202411", f"{NAME}_20241113_181537_2.atom", ["16051904"]),
    ("202412", f"{NAME}_20241212_181637_3.atom", ["16264501"]),
    ("202501", f"{NAME}_20250125_113810.atom", ["16051904"]),
    ("202501", f"{NAME}_20250128_175733_1.atom", ["16559659"]),
    ("202502", f"{NAME}_20250205_181433_3.atom", ["16616258"]),
    ("202502", f"{NAME}_20250224_151100_9.atom", ["16051904"]),
    ("202503", f"{NAME}_20250329_124159_2.atom", ["16559659"]),
    ("202504", f"{NAME}_20250404_183722_1.atom", ["16616258"]),
    ("202504", f"{NAME}_20250423_180636_1.atom", ["16264501"]),
    ("202505", f"{NAME}_20250516_204640_1.atom", ["17275270"]),
    ("202508", f"{NAME}_20250807_181115_1.atom", ["17275270"]),
]
# Awards that the price model has to pair well, or to leave out. They are in the folder `prices`.
PRICES = [
    ("202007", f"{NAME}_20200725_155546_10.atom", ["6142194"]),
    ("202008", f"{NAME}_20200819_151720_1.atom", ["6142194"]),
    ("202009", f"{NAME}_20200922_151650.atom", ["6352985"]),
    ("202012", f"{NAME}_20201223_170013.atom", ["6352985"]),
    ("202101", f"{NAME}_20210121_170015.atom", ["6352985"]),
    ("202105", f"{NAME}_20210514_150019_1.atom", ["7542539"]),
    ("202107", f"{NAME}_20210728_165920_1.atom", ["8027306"]),
    ("202108", f"{NAME}_20210805_154217_1.atom", ["8027306"]),
    ("202110", f"{NAME}_20211013_150017_2.atom", ["6142194"]),
    ("202110", f"{NAME}_20211028_161350_1.atom", ["7542539"]),
    ("202111", f"{NAME}_20211105_150031_1.atom", ["8619205"]),
    ("202111", f"{NAME}_20211122_130031.atom", ["8619205"]),
    ("202111", f"{NAME}_20211129_125248_4.atom", ["8027306"]),
    ("202210", f"{NAME}_20221003_170016.atom", ["11284743"]),
    ("202212", f"{NAME}_20221212_120043_1.atom", ["11284743"]),
    ("202212", f"{NAME}_20221215_103611_1.atom", ["11284743"]),
    ("202306", f"{NAME}_20230606_170026_4.atom", ["12870425"]),
    ("202308", f"{NAME}_20230808_173447_2.atom", ["12870425"]),
    ("202309", f"{NAME}_20230908_173812_3.atom", ["13327482"]),
    ("202311", f"{NAME}_20231110_184446_7.atom", ["13689504"]),
    ("202311", f"{NAME}_20231130_175457.atom", ["13689504"]),
    ("202312", f"{NAME}_20231215_175327_3.atom", ["13943943"]),
    ("202401", f"{NAME}_20240116_131206_1.atom", ["14133026"]),
    ("202402", f"{NAME}_20240221_175003_1.atom", ["14395403"]),
    ("202403", f"{NAME}_20240322_175657_1.atom", ["13327482"]),
    ("202404", f"{NAME}_20240403_175306.atom", ["14395403"]),
    ("202404", f"{NAME}_20240411_180329_4.atom", ["14133026"]),
    ("202405", f"{NAME}_20240506_175857_2.atom", ["14860932"]),
    ("202405", f"{NAME}_20240507_180519.atom", ["14870356"]),
    ("202405", f"{NAME}_20240510_180752_5.atom", ["14799321"]),
    ("202405", f"{NAME}_20240520_175712_4.atom", ["14870356"]),
    ("202405", f"{NAME}_20240524_175613_1.atom", ["14989563"]),
    ("202406", f"{NAME}_20240613_180120_1.atom", ["14870356"]),
    ("202408", f"{NAME}_20240805_175908_1.atom", ["14860932"]),
    ("202408", f"{NAME}_20240812_175448_4.atom", ["15481118"]),
    ("202411", f"{NAME}_20241120_130434_4.atom", ["15481118"]),
    ("202412", f"{NAME}_20241217_132123_1.atom", ["15481118"]),
    ("202503", f"{NAME}_20250327_134315_4.atom", ["13943943"]),
    ("202504", f"{NAME}_20250401_152235.atom", ["14395403"]),
]
ENTRY = re.compile(r"[ \t]*<entry>.*?</entry>\n?", re.DOTALL)
CONTACT = re.compile(r"[ \t]*<cac:Contact>.*?</cac:Contact>\n?", re.DOTALL)
# The number of a person. A tender won by one cannot be published here.
PERSON = re.compile(r">\s*(\d{8}|[XYZKLM]\d{7})[A-Z]\s*<")
GONE = re.compile(r"[ \t]*<at:deleted-entry\b.*?</at:deleted-entry>\n?", re.DOTALL)


def cut(page: str, tenders: list[str]) -> str:
    start = page[: page.index("<entry>")].rstrip(" \t")
    # Of the tenders taken off the platform, the ones asked for, or one if there is none.
    gone = GONE.findall(start)
    asked = [g for g in gone if any(f"/{t}" in g for t in tenders)]
    start = GONE.sub("", start) + "".join(asked or gone[:1])
    kept = [e for e in ENTRY.findall(page) if any(f"/{t}</id>" in e for t in tenders)]
    records = CONTACT.sub("", "".join(kept))
    if PERSON.search(records):
        raise ValueError(f"a person won one of these, so choose another: {tenders}")
    return start + records + "</feed>\n"


def main(national: Path, regions: Path) -> None:
    here = Path(__file__).parent
    past = [(f"past/{month}", name, tenders) for month, name, tenders in PAST]
    company = [(f"company/{month}", name, tenders) for month, name, tenders in COMPANY]
    explored = [(f"exploration/{month}", name, tenders) for month, name, tenders in EXPLORATION]
    priced = [(f"prices/{month}", name, tenders) for month, name, tenders in PRICES]
    for folder, name, tenders in TAKEN + past + company + explored + priced:
        source = regions if name.startswith(REGIONS) else national
        with zipfile.ZipFile(source / f"{Path(folder).name}.zip") as z:
            page = z.read(name).decode()
        (here / folder).mkdir(parents=True, exist_ok=True)
        (here / folder / name).write_text(cut(page, tenders))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
