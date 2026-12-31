# CSV Report Check Preflight

A free, local-first Agent Skill that checks authorised CSV files for structural and numeric-format hazards before reporting. It does not change source data, call a network service, expose raw values in its output or verify arithmetic claims.

## What it checks

- Duplicate or incompatible record IDs; blank or incompatible headers and inconsistent row widths.
- UTF-8 encoding and size limits.
- Numeric format hazards in explicitly selected columns, including decimal comma, ambiguous grouping and native digits.
- Bounded issue locations (logical CSV record and column indices).

Requires Python 3.12 in a trusted local directory on a filesystem supporting no-follow and nonblocking open (Linux tested). Never infer locale conventions or automatically transform input. ASCII identifiers and decimal-dot formats are a conservative compatibility contract, not the only valid CSV format.

## Try the fictional multilingual sample

From the skill directory:

```sh
cd assets
python ../scripts/preflight.py example.csv --id-column id --numeric-column amount
```

The original example has three rows with Chinese, Arabic and French product labels. The checker returns exit 1 and exactly one decimal-format hazard at record 2, column 3. Exit 0 means no supported hazards were found, not that the data or report is correct. Exit 2 means invalid input or no satisfactory structural inspection.

```sh
# From the root of this package
python test_preflight.py
```

54 local CLI scenarios passed. Independently spot-checked; installed-agent runtime not verified. Not a formal RFC conformance checker or a security boundary for hostile uploads.

## International readers

**简体中文：** 在生成报告前检查经授权的本地 UTF-8 CSV 文件的结构、重复记录编号及数字格式问题（例如小数逗号）。不会修改源文件，也不会验证报告中的计算。需要 Python 3.12；标识符和数字应采用规定的标准格式。

**日本語：** レポート作成前に、許可されたローカルの UTF-8 CSV ファイルの構造、重複 ID、数値形式（小数点のカンマなど）を検査します。元データは変更せず、報告書の計算を検証するものではありません。Python 3.12 が必要です。

**Español:** Inspecciona archivos CSV UTF-8 locales autorizados para detectar problemas de estructura, identificadores duplicados y formatos numéricos, como comas decimales. No modifica el origen ni verifica las cifras de un informe. Requiere Python 3.12 e identificadores con el formato admitido.

## Optional, separate paid tool

If you also need to recalculate explicit reported numeric claims against authorised CSV files and receive a structured evidence receipt, see the separate [CSV Numeric Claim Checker on Agensi](https://www.agensi.io/skills/csv-numeric-claim-checker). The free preflight works independently and does not require a purchase or an Agensi account.

## Optional hosted reconciliation

If an authorised workflow needs to compare an actual keyed dataset against a baseline and independently approved additions, removals or replacements, see our separate [Dataset Reconciliation – Approved Changes Gate on Apify](https://apify.com/sameitem_tools/declared-dataset-integrity-gate). It returns PASS/FAIL evidence for authorised non-sensitive public or fictional data only (up to 10,000 rows per snapshot, 4 MB). It does not verify source truth. $0.05 per completed audit; retrieval charges may apply. The free CSV preflight works independently; no hosted upload, purchase or account is required.

Apify Actor ID: `PkfGVj3cxfAOc1fT4`. [Read public Actor metadata](https://api.apify.com/v2/acts/PkfGVj3cxfAOc1fT4). Metadata lookup does not execute an audit.

## License

Free companion only: [MIT](LICENSE). Separate paid product is not part of this repository or license.
