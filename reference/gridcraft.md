# gridcraft — gridcraft-cli 0.7.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`gridcraft-cli --help`)

```
usage:
  gridcraft-cli info <file> [--json]                      sheets, used ranges, tables, charts, names
  gridcraft-cli convert <in> <out> [--sheet NAME]         xlsx/csv/tsv/json/html by extension
  gridcraft-cli eval <formula> [--in FILE] [--sheet S] [--cell A1] [--json]
  gridcraft-cli cat <file> [--range A1:D20] [--sheet S] [--formulas] [--csv]
  gridcraft-cli check <file-or-dir>... [--json] [--tolerance 1e-9] [--max-report N]
                     cached-value calc oracle + XLSX round-trip fidelity (exit 1 on any difference)
  gridcraft-cli run [--in FILE | --sample NAME] [--cmd 'id={json}']... [--script FILE.jsonl]
                     [--out FILE] [--print RANGE] [--quiet]
  gridcraft-cli commands [--json] [--search X]
  gridcraft-cli functions [--json] [--search X] [--category C]
  gridcraft-cli mcp [--connect PORT] [--in FILE | --sample NAME]
  gridcraft-cli send <port> <method> [json]
  gridcraft-cli version
```

## MCP tools (`craft_mcp.py tools gridcraft`)

- execute_command(command, params): Run ANY GridCraft command by id with JSON params — every ribbon/menu action is a command. Find ids and parameter docs with list_commands. Examples: {"command":"
- list_commands(search): List GridCraft commands: id, label, ribbon path, shortcut, a parameter description (`params`) and whether it can run right now. Use it to discover what execute_
- inspect_workbook(): Summary of the active workbook: title, path, dirty flag, sheets (name, used range, cell count, tables, charts, merges, filters, freeze panes), defined names, cu
- read_range(formatted, formulas, range, sheet): Read cell values from a range as rows (2-D array). Numbers/booleans/strings are returned as JSON values, empty cells as null, errors as {"error":"#DIV/0!"}. Wit
- write_range(range, values): Write a 2-D array of values starting at the top-left cell of `range` (rows of cells). Numbers, booleans, null (clears) and strings are accepted; strings startin
- set_cell(cell, input): Enter one cell exactly as if typed: a number, text, or a formula starting with = ("=AVERAGE(B2:B9)"). Dependent cells recalculate. Returns the command result; u
- get_cell(cell): Details of one cell: computed value and type, formula, display text, raw input, spill range, style, merge, comment and hyperlink.
- evaluate_formula(cell, formula): Evaluate a formula against the active sheet WITHOUT changing any cell, e.g. "=SUM(B2:B10)/COUNT(B2:B10)" or "=VLOOKUP(\"x\",A:B,2,FALSE)". `cell` sets the formu
- select(active, range): Set the selection (what commands without a `range` param act on). Multiple areas with commas: "A1:B2,D4". A "Sheet2!A1" prefix switches sheets.
- format_range(bold, borders, fillColor, fontColor, fontName, fontSize, horizontalAlign, italic, numberFormat, range, underline, wrapText): Apply several formats to a range in one call: bold, italic, underline, font name/size, font color, fill color, number format, horizontal alignment, wrap, border
- insert_chart(at, range, subtype, title, type): Insert a chart from a data range (first row/column used as series names and categories, like Excel). Returns the chart id.
- create_table(header, name, range, style): Format a range as an Excel table (structured references, banded rows, filter buttons). The first row is the header by default.
- sort_range(header, keys, range): Sort a range by one or more columns. keys: [{"column":"B","order":"desc"}, …] or just ["B"]. Without `range` the current region around the selection is sorted; 
- filter(blanks, clear, column, custom, range, top, values): Filter rows by a column (turns on AutoFilter on the current region, or `range`, when needed). Give `values` (keep rows whose cell text is one of them), `custom`
- open_workbook(path): Open a workbook file (.xlsx, .xlsm, .xls, .xlsb, .ods, .csv, .tsv, .txt, .json) and make it active. Excel 97-2003 .xls imports values, formulas and number forma
- save_workbook(path): Save the active workbook. The format follows the extension (.xlsx default; .csv/.tsv save the active sheet; .json; .html). Without `path` saves to the workbook'
- new_workbook(sample): Create a new workbook and make it active: blank, or a built-in sample ("budget", "sales", "grades").
- undo(steps): Undo the last change(s) to the active workbook.
- redo(steps): Redo the last undone change(s).
- screenshot(path): Save a PNG screenshot of the GridCraft window to `path`. Desktop app only (`gridcraft-cli mcp --connect 7979`).
- list_functions(category, search): List worksheet functions: name, category, signature and description. Filter with `search` (name or description) or `category`.

Find engine commands: `craft_mcp.py commands gridcraft --grep <word>` (ids + parameter docs).
