"""Read original XLSX values without editing a workbook or prior extraction code."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def column_index(cell_ref):
    value = 0
    for char in re.match(r"[A-Z]+", cell_ref).group():
        value = value * 26 + ord(char) - ord("A") + 1
    return value - 1


def read_workbook(path):
    with ZipFile(path) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(si.itertext()) for si in root]
        relationships = {
            el.attrib["Id"]: el.attrib["Target"]
            for el in ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        }
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        for sheet in workbook.find("m:sheets", NS):
            relationship = sheet.attrib[
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            ]
            target = relationships[relationship]
            target = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            root = ET.fromstring(archive.read(target))
            rows = []
            for row in root.findall("m:sheetData/m:row", NS):
                values = []
                for cell in row:
                    index = column_index(cell.attrib["r"])
                    values.extend([None] * (index + 1 - len(values)))
                    value_element = cell.find("m:v", NS)
                    value = value_element.text if value_element is not None else None
                    data_type = cell.attrib.get("t")
                    if data_type == "s" and value is not None:
                        value = shared[int(value)]
                    elif data_type == "inlineStr":
                        value = "".join(cell.find("m:is", NS).itertext())
                    elif data_type not in {"str", "e", "b"} and value is not None:
                        value = float(value)
                    values[index] = value
                rows.append(values)
            yield sheet.attrib["name"], rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--head", type=int, default=5)
    parser.add_argument("--sheet")
    parser.add_argument("--out")
    args = parser.parse_args()
    result = {}
    for path in args.paths:
        result[path] = {}
        for name, rows in read_workbook(path):
            if args.sheet and name != args.sheet:
                continue
            nonempty = [row for row in rows if any(value is not None for value in row)]
            result[path][name] = {
                "xml_rows": len(rows),
                "nonempty_rows": len(nonempty),
                "columns": max(map(len, rows), default=0),
                "head": nonempty[: args.head],
            }
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
