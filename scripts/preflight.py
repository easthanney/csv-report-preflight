#!/usr/bin/env python3
"""Bounded local CSV structural check; no claim arithmetic or external calls."""
import argparse
import csv
import io
import json
import os
import re
import stat
import sys
import unicodedata
from collections import defaultdict

MAX_BYTES=2_000_000
MAX_ROWS=20_000
MAX_COLS=100
MAX_SAMPLES=5
IDENT=re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
FILENAME=re.compile(r"[A-Za-z0-9_-]{1,128}\.csv\Z",re.IGNORECASE)
DECIMAL=re.compile(r"[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")

def read_csv(name):
    if not FILENAME.fullmatch(name):
        raise ValueError("Use a simple .csv basename in the trusted working directory; paths are not accepted.")
    # A local directory must be explicitly chosen by the operator. Do not follow file symlinks.
    if not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_NONBLOCK"):
        raise ValueError("This platform lacks the required no-follow/nonblocking file-open flags.")
    fd=os.open(name,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("Input must be a regular file.")
        if st.st_size>MAX_BYTES:
            raise ValueError("Input exceeds byte limit.")
        with os.fdopen(fd,"rb",closefd=False) as stream:
            data=stream.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise ValueError("Input exceeds byte limit.")
        return data
    finally:
        os.close(fd)

def classify_numeric(value):
    if not value: return "numeric_blank"
    if len(value)>40: return "numeric_too_long"
    if DECIMAL.fullmatch(value): return None
    # Categories are advisory only; no locale conversion or inference.
    if any(ord(c)>127 and (c.isdecimal() or c in "٫٬−＋") for c in value):
        return "numeric_unicode_digits_or_sign"
    if any(c in value for c in (",","'","\u00a0","\u202f")):
        return "numeric_locale_or_grouping"
    if value != value.strip() or any(c.isspace() for c in value):
        return "numeric_whitespace"
    if any(unicodedata.category(c)=="Sc" for c in value) or "%" in value:
        return "numeric_embedded_currency_or_percent"
    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?[eE][+-]?\d+",value,flags=re.ASCII):
        return "numeric_exponent"
    if re.fullmatch(r"[+-]?0[0-9]+(?:\.[0-9]+)?",value):
        return "numeric_leading_zero"
    return "numeric_other_format"

def preflight(raw,id_col,numeric_cols):
    issues={}
    def note(code,record=None,column=None):
        item=issues.setdefault(code,{"code":code,"occurrences":0,"samples":[]})
        item["occurrences"]+=1
        if len(item["samples"])<MAX_SAMPLES and (record is not None or column is not None):
            item["samples"].append({**({"record":record} if record is not None else {}),**({"column_index":column} if column is not None else {})})
    if raw.startswith(b"\xef\xbb\xbf"): note("utf8_bom")
    if b"\x00" in raw: note("nul_byte")
    try:
        text=raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return {"status":"INVALID","reason":"not valid UTF-8","limitations":LIMITATIONS}
    csv.field_size_limit(131_072)
    reader=csv.reader(io.StringIO(text,newline=""),strict=True)
    try:
        header=next(reader,None)
        if not header:
            return {"status":"INVALID","reason":"missing header","limitations":LIMITATIONS}
        if len(header)>MAX_COLS:
            return {"status":"INVALID","reason":"column limit exceeded","limitations":LIMITATIONS}
        seen=set()
        for i,h in enumerate(header,1):
            if not h: note("empty_header",column=i)
            elif not IDENT.fullmatch(h): note("header_not_ascii_identifier",column=i)
            if h in seen: note("duplicate_header",column=i)
            seen.add(h)
        id_index=header.index(id_col) if header.count(id_col)==1 else None
        if id_index is None: note("id_column_missing_or_ambiguous")
        indices=[]
        for n in numeric_cols:
            if header.count(n)!=1: note("numeric_column_missing_or_ambiguous")
            else: indices.append(header.index(n))
        ids=set(); rows=0
        for row in reader:
            rows+=1
            if rows>MAX_ROWS:
                return {"status":"INVALID","reason":"row limit exceeded","limitations":LIMITATIONS}
            # Logical record number after header, not a physical text line.
            if len(row)!=len(header):
                note("row_width_mismatch",rows)
                continue
            if id_index is not None:
                v=row[id_index]
                if not IDENT.fullmatch(v): note("invalid_id",rows,id_index+1)
                elif v in ids: note("duplicate_id",rows,id_index+1)
                else: ids.add(v)
            for index in indices:
                issue=classify_numeric(row[index])
                if issue: note(issue,rows,index+1)
        if rows==0: note("no_data_records")
    except csv.Error:
        return {"status":"INVALID","reason":"malformed CSV or field size limit exceeded","limitations":LIMITATIONS}
    return {"status":"HAZARDS" if issues else "NO_HAZARDS_FOUND",
            "records":rows,"columns":len(header),"requested_numeric_columns":len(numeric_cols),
            "issues":list(issues.values()),"limitations":LIMITATIONS}

LIMITATIONS={
    "scope":"Structural and explicitly designated numeric format checks only.",
    "source_authenticity":"NOT_CHECKED","source_completeness":"NOT_CHECKED",
    "numeric_claim_arithmetic":"NOT_CHECKED","locale_interpretation":"NOT_CHECKED",
    "notes":"No totals, counts of business quantities, financial advice, transformations, source hashes or audit receipts. Record counts are structural only. Native UTF-8 nonnumeric text is accepted."
}

def main():
    parser=argparse.ArgumentParser(description="Check local CSV schema and numeric format hazards.")
    parser.add_argument("filename",help="Simple CSV filename in current trusted working directory")
    parser.add_argument("--id-column",required=True,help="Exact unique record identifier header")
    parser.add_argument("--numeric-column",required=True,action="append",help="Exact numeric column header; repeat for each")
    args=parser.parse_args()
    try:
        if len(args.numeric_column)>MAX_COLS or len(set(args.numeric_column))!=len(args.numeric_column):
            raise ValueError("Specify distinct numeric columns within the column limit.")
        if args.id_column in args.numeric_column:
            raise ValueError("ID column cannot also be marked numeric.")
        result=preflight(read_csv(args.filename),args.id_column,args.numeric_column)
    except (OSError,ValueError):
        result={"status":"INVALID","reason":"Cannot read bounded regular CSV or invalid argument selection.","limitations":LIMITATIONS}
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return {"NO_HAZARDS_FOUND":0,"HAZARDS":1,"INVALID":2}[result["status"]]
if __name__=="__main__":sys.exit(main())
