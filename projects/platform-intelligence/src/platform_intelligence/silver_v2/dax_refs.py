"""Focused static DAX and limited Power Query reference extraction.

This module does not execute expressions. It extracts a documented subset of
references and records unsupported or dynamic constructs explicitly.
"""

from __future__ import annotations

import re

DAX_PARSER_VERSION = "silver-dax-refs-1"
M_PARSER_VERSION = "silver-m-refs-1"

DAX_FUNCTIONS = {
    "SUM", "SUMX", "AVERAGE", "MIN", "MAX", "COUNT", "COUNTA", "COUNTROWS", "DISTINCTCOUNT",
    "CALCULATE", "CALCULATETABLE", "FILTER", "ALL", "ALLEXCEPT", "ALLSELECTED", "VALUES",
    "RELATED", "RELATEDTABLE", "DIVIDE", "IF", "SWITCH", "AND", "OR", "NOT", "TRUE", "FALSE",
    "DATEADD", "DATESYTD", "DATESMTD", "DATESQTD", "SAMEPERIODLASTYEAR", "PARALLELPERIOD",
    "TOTALYTD", "TOTALMTD", "TOTALQTD", "CALENDAR", "DATE", "YEAR", "MONTH", "DAY",
    "FORMAT", "SELECTEDVALUE", "HASONEVALUE", "ISBLANK", "BLANK", "EARLIER", "EARLIEST",
    "VAR", "RETURN", "IN", "ASC", "DESC",
}

DYNAMIC_FUNCTIONS = {
    "SELECTEDMEASURE", "SELECTEDMEASURENAME", "SELECTEDMEASUREFORMATSTRING",
    "ISSELECTEDMEASURE", "FIELDPARAMETER",
}


def extract_dax_references(expression: str | None) -> dict:
    if expression is None or str(expression).strip() == "":
        return {
            "parser_status": "not_evaluated",
            "references": [],
            "limitations": ["empty_expression"],
            "parser_version": DAX_PARSER_VERSION,
        }
    text = str(expression)
    tokens, limitations = _tokenize_dax(text)
    variables = _variable_names(tokens)
    references = []
    seen = set()
    dynamic = False
    index = 0
    while index < len(tokens):
        token = tokens[index]
        upper = token.upper()
        if upper in DYNAMIC_FUNCTIONS:
            dynamic = True
            limitations.append(f"dynamic:{upper}")
        if token.startswith("[") and token.endswith("]"):
            name = token[1:-1]
            if name:
                item = {"kind": "unqualified", "table_name": None, "object_name": name, "reference": f"[{name}]"}
                key = (item["kind"], item["reference"])
                if key not in seen:
                    seen.add(key)
                    references.append(item)
            index += 1
            continue
        table_name = None
        if token.startswith("'") and token.endswith("'") and index + 1 < len(tokens) and tokens[index + 1].startswith("["):
            table_name = token[1:-1].replace("''", "'")
        elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token) and index + 1 < len(tokens) and tokens[index + 1].startswith("["):
            if token.upper() not in DAX_FUNCTIONS and token not in variables:
                table_name = token
        if table_name and index + 1 < len(tokens) and tokens[index + 1].startswith("["):
            object_name = tokens[index + 1][1:-1]
            reference = f"{table_name}[{object_name}]"
            item = {"kind": "qualified", "table_name": table_name, "object_name": object_name, "reference": reference}
            key = (item["kind"], item["reference"])
            if key not in seen:
                seen.add(key)
                references.append(item)
            index += 2
            continue
        index += 1
    status = "parsed"
    if dynamic or limitations:
        status = "partial"
    if not references and (dynamic or limitations):
        status = "partial" if dynamic else "unsupported"
    return {
        "parser_status": status,
        "references": references,
        "limitations": sorted(set(limitations)),
        "parser_version": DAX_PARSER_VERSION,
        "dynamic": dynamic,
    }


def extract_m_shared_references(expression: str | None, known_names: set[str]) -> dict:
    if expression is None or str(expression).strip() == "":
        return {
            "parser_status": "not_evaluated",
            "references": [],
            "limitations": ["empty_expression"],
            "parser_version": M_PARSER_VERSION,
        }
    text = str(expression)
    stripped, limitations = _strip_m_noise(text)
    references = []
    seen = set()
    for name in sorted(known_names):
        if not name:
            continue
        quoted = f'#"{name}"'
        pattern = rf'(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])'
        if quoted in stripped or re.search(pattern, stripped):
            if name not in seen:
                seen.add(name)
                references.append({"kind": "shared_expression", "object_name": name, "reference": name})
    status = "parsed" if references or not limitations else "partial"
    if not known_names:
        limitations.append("no_shared_expression_inventory")
        status = "unsupported"
    return {
        "parser_status": status,
        "references": references,
        "limitations": sorted(set(limitations)),
        "parser_version": M_PARSER_VERSION,
    }


def _tokenize_dax(text: str) -> tuple[list[str], list[str]]:
    tokens: list[str] = []
    limitations: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char.isspace():
            index += 1
            continue
        if text.startswith("//", index):
            newline = text.find("\n", index)
            index = length if newline < 0 else newline + 1
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                limitations.append("unterminated_comment")
                break
            index = end + 2
            continue
        if char == '"':
            index += 1
            while index < length:
                if text[index] == '"' and index + 1 < length and text[index + 1] == '"':
                    index += 2
                    continue
                if text[index] == '"':
                    index += 1
                    break
                index += 1
            else:
                limitations.append("unterminated_string")
            continue
        if char == "'":
            index += 1
            value = []
            while index < length:
                if text[index] == "'" and index + 1 < length and text[index + 1] == "'":
                    value.append("'")
                    index += 2
                    continue
                if text[index] == "'":
                    index += 1
                    break
                value.append(text[index])
                index += 1
            else:
                limitations.append("unterminated_quoted_identifier")
            tokens.append("'" + "".join(value) + "'")
            continue
        if char == "[":
            end = text.find("]", index + 1)
            if end < 0:
                limitations.append("unterminated_bracket")
                break
            tokens.append(text[index : end + 1])
            index = end + 1
            continue
        if char.isalnum() or char == "_":
            start = index
            index += 1
            while index < length and (text[index].isalnum() or text[index] == "_"):
                index += 1
            tokens.append(text[start:index])
            continue
        tokens.append(char)
        index += 1
    return tokens, limitations


def _variable_names(tokens: list[str]) -> set[str]:
    names = set()
    index = 0
    while index < len(tokens) - 1:
        if tokens[index].upper() == "VAR" and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tokens[index + 1] or ""):
            names.add(tokens[index + 1])
        index += 1
    return names


def _strip_m_noise(text: str) -> tuple[str, list[str]]:
    limitations = []
    result = []
    index = 0
    length = len(text)
    while index < length:
        if text.startswith("//", index):
            newline = text.find("\n", index)
            index = length if newline < 0 else newline + 1
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                limitations.append("unterminated_comment")
                break
            index = end + 2
            continue
        if text[index] == '"':
            index += 1
            while index < length and text[index] != '"':
                index += 1
            index += 1
            continue
        result.append(text[index])
        index += 1
    return "".join(result), limitations
