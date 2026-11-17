# wordcraft — wordcraft-cli 0.7.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`wordcraft-cli --help`)

```
wordcraft-cli — WordCraft from the command line

USAGE:
  wordcraft-cli convert <in> <out> [--markup] [--format wordml2003|flatopc]
                                              convert between formats (docx, doc [read], pdf, odt, rtf, html, md, tex, txt, json, png,
                                              xml); an .xml file is a Word XML Document (Flat OPC), or with
                                              --format wordml2003 a Word 2003 XML Document;
                                              --markup (Print Markup): comments beside each page and
                                              tracked changes in pdf/png, a comment list in html/md/txt
  wordcraft-cli info <file>                   pages, words, paragraphs, properties (JSON)
  wordcraft-cli text <file>                   plain text
  wordcraft-cli inspect <file>                document structure (JSON)
  wordcraft-cli render <file> <out.png> [--page N] [--scale S]
  wordcraft-cli run [--file F | --template T] --cmd 'id={json}' [--cmd …] [--save OUT] [--print]
                    [--author NAME]           run commands headlessly, then save (--author names
                                              who tracked changes and comments are by)
  wordcraft-cli commands [--json]             list every command
  wordcraft-cli parity [--markdown]           feature-catalog parity
  wordcraft-cli mcp [--connect HOST:PORT | --author NAME] [--automation-read-root DIR] [--automation-write-root DIR]
                                              MCP server on stdio (headless, or bridged to the app).
                                              --automation-read-root / --automation-write-root confine
                                              the files the agent's commands read (open, insert text
                                              or picture, mail-merge data, templates…) and write (save,
                                              export, merge output…) to DIR, links followed; a root left
                                              out grants none of its access. They apply to the headless
                                              server and are an error with --connect.
  wordcraft-cli zotero <command> <file> [--cmd 'id={json}' …] [--save OUT] [--trace] [--port P]
                                              run a Zotero command on a document (Zotero must be
                                              running): addEditCitation, addEditBibliography,
                                              addNote, refresh, removeCodes, setDocPrefs
                                              (--cmd runs first, e.g. --cmd caret.docEnd)
  wordcraft-cli --version
```

## MCP tools (`craft_mcp.py tools wordcraft`)

- list_commands(query): Every WordCraft command: id, label, ribbon location, shortcut and params. Filter with `query`.
- execute(command, params): Run one command by id with params, e.g. {command:"format.bold"} or {command:"insert.table", params:{rows:3, cols:4}}.
- batch(commands, keepGoing): Run commands in order; stops at the first error unless keepGoing.
- new_document(template): Start a document: blank, sample, letter, resume or report.
- open_document(path): Open a .docx, .doc, .odt, .rtf, .md, .tex, .html, .txt or .json file, or any other text file (.m3u, .log, .ini…) as plain text.
- save_document(path): Save (format from the extension: docx, pdf, odt, rtf, html, md, tex, txt, png).
- type_text(paragraphs, text): Type at the caret (replacing the selection). Use \n... for line breaks inside text; use execute text.newParagraph for new paragraphs, or `paragraphs: true` to s
- select_text(occurrence, text): Select the n-th occurrence of some text.
- get_text(): Plain text of the document body.
- inspect_document(): Structure: blocks with text, styles, formatting runs, lists, tables, sections, parts, selection, pages.
- render_page(page, scale): Render a page to PNG to look at the result.
- parity(): WordCraft's command coverage of the word-processor feature catalog.
- screenshot(): Screenshot of the whole WordCraft window (desktop app only).
- click(cmd, count, shift, x, y): Click at window coordinates (desktop app only).
- key(alt, cmd, key, shift): Press a key with modifiers (desktop app only), e.g. {key:"B", cmd:true}.
- ui_inspect(): UI state: tab, panes, dialog, page rectangles on screen, caret (desktop app only).

Find engine commands: `craft_mcp.py commands wordcraft --grep <word>` (ids + parameter docs).
