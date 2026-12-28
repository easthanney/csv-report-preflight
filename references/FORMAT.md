# Format guide

CSV input is comma-separated, UTF-8, with one header record. This preflight uses a conservative format contract rather than trying to decide which locale is correct.

- Headers and unique IDs: 1–64 ASCII letters, digits, underscore or hyphen. A Unicode header can be legitimate but falls outside this contract. Duplicate/blank headers, invalid IDs, and duplicate IDs are reported.
- Numeric fields: decimal strings such as `-12.50`, `0`, `+25` with up to 40 characters. Blank cells, decimal commas, thousands separators, native digits, embedded currency symbols/percentages, padding, scientific notation and leading zeros are flagged rather than converted.
- Native-language labels and notes outside the designated columns are accepted as UTF-8. They are neither translated nor evaluated.
- A UTF-8 byte order mark is flagged as a potential compatibility issue; invalid UTF-8 is INVALID. NUL bytes are flagged. Detected CSV parser errors, nonregular inputs, and resource-limit breaches are INVALID. This is not a formal RFC 4180 conformance check; permissive parser cases, such as quotes embedded in unquoted text fields, may not be flagged.
- Bounds: 2,000,000 bytes, 20,000 data records, 100 columns, 131,072 characters per field. Issue counts include all checked records; samples capped at five per issue category. Width-mismatched records are not further interpreted. IDs are structural and raw field values are not included in the output.
- A decimal comma such as `8,25` may mean 8.25 in a supported locale, and `1,234` has multiple interpretations. Confirm the source's locale independently. The script intentionally neither calculates nor converts.
- This script does not perform claim arithmetic, verify source completeness/authenticity, generate source hashes or receipts, parse spreadsheet formulas, assess meaning or accept arbitrary paths. Use only trusted local directories with no concurrent mutation. It is not a hardened service for processing attacker-controlled files.
