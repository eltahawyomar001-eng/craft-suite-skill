# pdfcraft — pdfcraft-cli 0.8.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`pdfcraft-cli --help`)

```
pdfcraft-cli info   <file.pdf> [--password PW]            document summary as JSON
pdfcraft-cli render <file.pdf> --page N [--dpi 96] --out x.png   (.png, .jpg, .tif or .pam)
pdfcraft-cli text   <file.pdf> [--page N]                  extracted text (pages separated by form feeds)
pdfcraft-cli edit   <in.pdf> --out out.pdf [--rotate 1,3:90] [--delete 2,4] [--move 5:1]
                      [--insert-blank 1] [--title T] [--author A] [--full]
                      (options run in order; page numbers refer to the document after the earlier options)
pdfcraft-cli combine <a.pdf> <b.pdf> … --out combined.pdf
pdfcraft-cli extract <in.pdf> --pages 1,3,5 --out out.pdf
pdfcraft-cli split   <in.pdf> (--every N | --before 3,7) [--out-dir DIR]
pdfcraft-cli check  <files or dirs…> [--timeout 20] [--dpi 36] [--json out.json]
pdfcraft-cli audit  <file.pdf> [--password PW]            find faux redactions (fails when found)
pdfcraft-cli batch <files or dirs...> --steps convert,ocr,optimize --out-dir DIR
                      [--recursive] [--root DIR] [--stop-on-error]
                      [--ppi 150] [--quality 60] [--dpi 300] [--language en] [--ocr-all-pages]
pdfcraft-cli tools                                       automation tools and their JSON Schemas
pdfcraft-cli run    <tool> [key=value …] [--root DIR] [--out image.png]
pdfcraft-cli run    --script steps.json [--root DIR]      [{"tool": "doc_open", "args": {…}}, …]
pdfcraft-cli mcp    [--root DIR] [--compact]              MCP server on stdin/stdout (opt-in)
                                                           --compact lists a core set of tools plus tool_search and tool_call
pdfcraft-cli ui     --control FILE <method> [key=value …] [--out shot.png]
                                                           drive a running app started with --control FILE
help and feedback: https://discord.gg/artcraft
```

## MCP tools (`craft_mcp.py tools pdfcraft`)

- doc_batch(dpi, language, out_dir, paths, ppi, quality, recursive, skip_text_pages, steps, stop_on_error): Run convert, ocr and/or optimize over files and folders, one file at a time. recursive defaults to false. Preserve paths relative to each selected folder inside
- doc_open(password, path): Open a PDF file and return its document id, page count and whether it can be edited.
- doc_list(): List the open documents with their ids, page counts and unsaved state.
- doc_info(doc): Metadata, page sizes and labels, bookmarks, annotations, form fields, links, layers, attachments, fonts, security and repair notes.
- doc_close(discard_changes, doc): Close a document. Fails if it has unsaved changes unless discard_changes is true.
- doc_save(doc, flatten_fill_sign, full, path): Save to its own file (an incremental update, which keeps signatures valid) or to a new path (a full rewrite). The write is atomic. flatten_fill_sign bakes Fill 
- doc_set_info(doc, key, value): Set a document information entry such as Title, Author, Subject or Keywords; an empty value removes it. When the file has XMP metadata, the matching XMP propert
- page_render(doc, dpi, hide_text_block, page): Render one page to a PNG image (default 96 dpi, at most 600).
- object_list(doc, page): List existing paragraphs, Image/Form artwork and added content once, with source kind/index references, displayed rectangles and document generation. Indexes ch
- object_move(doc, generation, objects, offset, page): Atomically translate 1–1000 mixed references from object_list by [dx, dy] in displayed points (right/down). Preserves glyph codes, fonts, image data and relativ
- text_extract(doc, pages, rect): Extract the text of some or all pages, in reading order. With rect, only the text inside that rectangle on each page, as Column select takes it: one row per vis
- text_find(doc, limit, query, skip, start_page): Find a phrase (case-insensitive, whitespace-normalised) and return matches in page order with page and line rectangles in points (origin top-left). Reads growin
- page_rotate(degrees, doc, orientation, pages, subset): Rotate pages by a multiple of 90 degrees (positive is clockwise): the listed pages (default all), filtered like Acrobat's Rotate Pages by subset (all, even, odd
- page_enhance_camera(corners, doc, level, mode, page): Straighten a photographed document (Scan & OCR ▸ Enhance ▸ Camera image): the part of the page inside the four corners (x1, y1, … x4, y4 in top-left-origin poin
- page_delete(doc, pages): Delete pages. Undoable until saved.
- page_move(doc, pages, to): Move pages so the first of them lands at position `to` (1-based, counted before the move). Undoable.
- page_insert_blank(at, doc, height, width): Insert a blank page so it becomes page `at`. Size defaults to the neighbouring page. Undoable.
- page_insert_file(at, doc, pages, path): Insert pages of another PDF so the first becomes page `at`. Undoable.
- page_extract(delete, doc, open, out, out_dir, pages, separate): Copy pages into a new PDF (links, bookmarks, fields and layers that belong to them come along). separate: true writes each page as its own file into out_dir; de
- doc_combine(field_conflicts, groups, open, out, pages, passwords, paths): Combine files, in order, into one PDF (bookmarks are kept under one entry per file). Images (PNG, JPEG, TIFF, GIF, BMP, JPEG 2000) and .txt files are made into 
- doc_create_multiple(mode, open, out, out_dir, pages, paths): Convert several files (PDFs, PNG/JPEG/JPEG 2000/TIFF/GIF/BMP images, .txt files) to PDF in one run. mode "combine" (default) joins them, in order, into one PDF 
- doc_split(before, bookmarks, doc, every, max_mb, out_dir): Split into several files written to out_dir: every N pages, before given pages, at top-level bookmarks (bookmarks: true; files named after them, repeated titles
- bookmark_list(doc, limit, offset): The bookmarks in outline order, one page at a time: each with its path (1-based, as the other bookmark tools take it), title, target page and open state, and it
- bookmark_add(doc, page, parent, position, title): Add a bookmark that goes to a page, under a parent bookmark (or at the top level), at a position. Undoable.
- bookmark_rename(doc, path, title): Change a bookmark's title. Undoable.
- bookmark_delete(doc, path): Delete a bookmark and the bookmarks under it. Undoable.
- bookmark_move(doc, parent, path, position): Move a bookmark (with its children) under another parent, or within its level. Undoable.
- bookmark_set_page(doc, page, path): Point a bookmark at another page. Undoable.
- bookmark_from_structure(doc): Make bookmarks from the document's tagged headings (H, H1-H6), nested by level under a new first bookmark titled "Untitled". Fails if the document has no tagged
- page_number(doc, from, prefix, start, style, to): Label a range of pages (e.g. i, ii, iii for front matter, or A-1, A-2 for an appendix). Later pages keep their labels. Undoable.
- form_fields(doc): Every interactive form field: name, type (text, checkbox, radio, combo, list, button, signature), value, options, page, rect (top-left-origin points) and rotati
- form_fill(doc, values): Set several fields at once (one undo step). values maps field names (from form_fields) to: a string for text fields, combo boxes and radio groups (an option), t
- form_reset(doc, fields): Reset fields to their default values: all of them, or only those listed. Undoable.
- form_add_field(caption, doc, editable, export, group, multi_select, multiline, name, options, page, rect, type): Add a form field on a page. type: text, date, checkbox, radio, combo, list, button, image (a picture placeholder; fill it with form_set_image), signature. rect 
- stamp_custom(at, author, doc, file_page, name, page, path): Stamp a picture: a PDF page (file_page, default 1) or an image file, centred at at [x, y] (points from the top-left of the displayed page) at its natural size, 
- form_set_image(doc, field, path): Show an image file (PNG, JPEG, TIFF, GIF or BMP) in an image field or button, scaled to fit and centred (what clicking an image field does). On an XFA form the 
- form_set_props(align, appearance, calculate, check_style, default, doc, field, fields, flags, font_size, format, locked, max_length, multiline, name, options, read_only, rect, required, rotation, tooltip, validate): Change field properties: give field for one field, or fields for a list of unique field names (1–1000). A bulk change is atomic and one Undo step; an invalid or
- form_tab_order(doc, field, move, order, pages): Set the tab order of pages (default all): row (top to bottom, left to right), column, structure, or annotations (unspecified). Or order tabs manually: `field` w
- doc_export_data(doc, path, what): Write comments and/or form data to path; the extension picks the format: .xfdf or .fdf (comments and/or fields), .xml, .csv or .txt (form data). For an XFA form
- doc_import_data(doc, path): Import comments and/or field values from an XFDF, FDF, XML, CSV or tab-delimited text file (detected from its content). Comments with the same name are replaced
- form_delete_field(doc, field): Delete a form field and all its widgets. Undoable.
- redact_mark(author, case_sensitive, code_set, codes, doc, fill, find, overlay, page, pages, pattern, rect, whole_pages, whole_words, words): Mark content for redaction (nothing is removed until redact_apply). One of: rect [x0, y0, x1, y1] (points from the top-left of the displayed page) with page; fi
- redact_apply(doc, pages): Apply the redaction marks (all, or those on pages): text, images, vectors, comments and form fields under them are removed for good and boxes are drawn in their
- redact_clear(doc): Remove every redaction mark without applying it. Undoable.
- doc_hidden_info(doc): What Remove Hidden Information would remove, by category (metadata, attachments, comments, form-fields, hidden-text, hidden-layers, bookmarks, links-actions-scr
- doc_remove_hidden(categories, doc): Remove the listed categories (see doc_hidden_info), or every category when none are listed (Sanitize Document). Form fields are flattened so their values stay v
- doc_audit_redactions(doc): Find faux redactions: opaque filled rectangles painted over text that is still extractable, and /Redact annotations that were marked but never applied. Paint-or
- printers(): The printers the system's print spooler knows (CUPS on macOS and Linux), with the default marked.
- printer_options(printer): A printer driver's own job options (CUPS: from its PPD), such as the paper tray, paper type or finishing: key, label, group, default and choices. Pass chosen va
- doc_print(auto_rotate, binding, booklet_subset, border, collate, comments_forms, copies, cut_marks, doc, duplex, grayscale, layout, options, order, orientation, overlap, pages, paper, path, per_sheet, printer, reverse, scale, subset): Print with Acrobat's Print dialog options, or save the print-ready PDF. pages: a range such as "1-3, 6, 9-" (page labels allowed; default all); subset odd/even;
- content_list(doc): Text and images added with page_add_text/page_add_image (or Edit a PDF ▸ Add content), per page with a 1-based index, rect (points from the top-left of the page
- page_add_text(align, at, bold, color, doc, font, italic, page, rect, size, text, width): Add text as page content (not a comment). Place it with at [x, y] (top-left, points from the top-left of the displayed page) and width (wrap width, default 200)
- page_add_image(doc, page, path, rect): Add an image file (PNG, JPEG, TIFF, GIF, BMP) as page content: in rect (points from the top-left of the page), or centred at its natural size (shrunk to fit). U
- content_update(align, bold, color, crop, doc, flip_h, flip_v, font, image, index, italic, page, rect, rotate, size, text): Move/resize (rect), retype (text) or restyle (font, size, bold, italic, color, align) an added item (page, index from content_list). Images: rotate (degrees, mu
- content_delete(doc, index, page): Delete an added item (page, index from content_list). Undoable.
- link_list(doc): Every link: page, 1-based index (for link_edit/link_delete), rect (points from the top-left of the page), and where it goes (url or to_page).
- link_open(allow_absolute, doc, index, page, password): Follow a local GoToR link in PdfCraft: open the referenced PDF as a new document, respecting --root. page and index use link_list numbering. Named destinations 
- link_add(color, doc, highlight, page, rect, to_page, url, visible, width): Add a link over rect on page that opens url or goes to to_page. Appearance: visible (rectangle), color, width 1-3, highlight none/invert/outline/inset. Undoable
- link_edit(color, doc, highlight, index, page, rect, to_page, url, visible, width): Change a link's rect, destination (url or to_page) or appearance. Undoable.
- link_delete(doc, index, page): Delete one link (page, index from link_list). Undoable.
- links_from_urls(doc): Find web addresses (http://, https://, www.) in the text of every page and make them clickable links. Returns the URLs. Undoable.
- links_remove(doc, pages): Remove every link in the document (or on the given pages). Undoable.
- measure_distance(author, doc, label, page, points): Add an undoable two-point distance annotation using the scale of the first point's viewport.
- measure_perimeter(author, doc, label, page, points): Add an undoable connected-line length annotation. To include a closing edge, repeat the first point at the end.
- measure_area(author, doc, label, page, points): Add an undoable area annotation from a simple polygon. The last edge closes automatically.
- measure_info(doc, page, points, type): Calculate a live distance, perimeter or area, deltas, angle and scale without adding an annotation. Incomplete paths are allowed.
- measure_list(doc, page): Saved measurement annotations with calculated values, scale and vertices in display coordinates. Measurements with unsupported imported formats (compound or fra
- measure_scale(at, distance, doc, name, page, points, precision, rect, unit, units_per_point): Read the scale at a point, or add a rectangular viewport using units_per_point or two calibration points and their real-world distance. Existing measurements re
- measure_snap(at, doc, endpoints, intersections, midpoints, page, paths, tolerance): Snap a point to vector paths, endpoints, midpoints or intersections. Coordinates and tolerance are in display points. Bounded extraction reports truncated geome
- measure_export(doc, out): Atomically write saved measurement values, labels, authors and scale ratios as spreadsheet-safe CSV. Returns how many unsupported measurements were left out.
- comment_list(doc, page): Every comment (annotation other than links, form widgets and pop-ups) with its page, index, id, type, author, text, date, rectangle, colour, review status and r
- comment_add(all, at, author, color, contents, doc, dynamic, endings, fill, find, font_size, from, icon, knee, opacity, page, path, points, quads, rect, stamp, strokes, to, type, width): Add a comment as Acrobat's commenting tools do. Geometry is in points with the origin at the top-left of the displayed page, y down (as in page_render images at
- comment_reply(author, doc, id, index, page, text): Add a reply to a comment's thread. Undoable.
- comment_set_status(author, doc, id, index, page, status): Set a comment's review status (Acrobat: Set status), recorded as a status reply. Undoable.
- sign_list(doc): Every signature field with its validation: status (valid, unknown = intact but the signer isn't trusted, invalid, unsigned), signer and certificate, date, reaso
- sign_id_create(country, email, key, name, organization, password, path, unit, years): Create a self-signed digital ID and save it as a password-protected .p12 file (Acrobat: Configure a new digital ID ▸ Create a new digital ID ▸ Save to file). De
- sign_windows_ids(): Windows: signing identities in the Current User Personal certificate store (certificate details and the windows: reference sign_document takes). Private keys re
- sign_keychain_ids(): macOS: the signing identities in the user's keychains (certificate details and the keychain: reference sign_document takes). The private keys stay in the Keycha
- sign_document(certify, contact, doc, field, graphic, id, location, out, page, password, reason, rect): Sign with a digital ID (a .p12/.pfx path, or on macOS a Keychain identity: "keychain:<common name or fingerprint>" from sign_keychain_ids, or on Windows a store
- sign_trust(clear, password, paths): Add certificates (.cer/.crt/.pem/.der, or the certificates in a .p12 with `password`) to the trusted certificates used to validate signatures, or clear the list
- comment_mark(author, doc, id, index, marked, page): Mark or unmark a comment with a checkmark (Acrobat: Mark with checkmark), recorded as a private reply. Undoable.
- comment_lock(doc, id, index, locked, page): Lock or unlock a comment (Properties ▸ Locked). Locked comments can't be moved, resized, restyled or deleted; their text stays editable. Undoable.
- comments_hide(doc, hidden): Hide or show every comment on the page (fields and links still draw). A view setting: the file doesn't change.
- view_reading_colors(background, doc, line_art, mode, only_black, text): Set the document's reading colours (Acrobat's Replace Document Colors, in the Reading Options): solid text and line-art paints are remapped for readability and 
- comments_summarize(doc, open, out, sort): Make a PDF summarising every comment (number, author, type, date, text, replies), sorted by page, author, date or type.
- comment_edit(color, contents, doc, fill, id, index, move, opacity, page, rect, width): Change a comment's text, colour, opacity, line width, fill (rectangle/oval/polygon; "none" removes it), rectangle (rectangle/oval/text box/stamp) or position (`
- comment_image_preview(doc, dpi, id, index, layer, page): Return a PNG of the page without the selected image signature/initials (layer=background, default), or its embedded image with alpha (layer=image). Includes the
- comment_delete(doc, id, index, page): Delete a comment with its pop-up and replies. Undoable.
- doc_protect(accessibility, changes, compatibility, copy, doc, encrypt_metadata, open_password, permissions_password, printing): Encrypt the document (applied by the next doc_save, a full rewrite). open_password is needed to open it. permissions_password is needed to change security and l
- doc_unprotect(doc): Remove password security (the document must have been opened with its permissions password, or have none). Applied by the next doc_save. Undoable.
- page_replace(doc, from_pages, pages, path): Replace the content of pages with pages of another PDF (same count). Links, comments, form fields and bookmarks on the original pages stay, as in Acrobat. Undoa
- page_duplicate(doc, pages): Insert copies of pages after the last of them (fonts and images are shared, not copied). Undoable.
- page_set_box(box, doc, margins, pages, rect): Set a page box (crop by default; also trim, bleed, art, media) on pages: either margins in points from the media box [left, bottom, right, top], or an absolute 
- doc_header_footer(color, doc, font_size, footer_center, footer_left, footer_right, header_center, header_left, header_right, margins, pages, replace, start_number): Add a header and/or footer to pages. Text boxes: header_left/center/right, footer_left/center/right. Tokens: <<1>> page number, <<n>> page count, <<1 of n>>, <<
- doc_watermark(behind, color, doc, file, file_page, font_size, offset_x, offset_y, opacity, pages, replace, rotation, scale, text): Add a watermark to pages: text, or a picture from `file` (an image, or page `file_page` of a PDF) at `scale` of the page (default 0.5); rotated (degrees counter
- doc_background(color, doc, file, file_page, opacity, pages, replace, scale): Fill page backgrounds with a colour, or a picture from `file` (an image, or page `file_page` of a PDF) fitted at `scale` (default 1), behind the content. Undoab
- doc_remove_marks(doc, kind): Remove every header and footer, watermark or background PdfCraft (or a compatible tool) added. Undoable.
- doc_export_images(doc, dpi, folder, format, pages, quality): Write pages as PNG, JPEG or TIFF files (`<name>_page_<n>.png|jpg|tif`) into a folder, at a resolution (default 150 dpi). JPEG and TIFF are flattened onto white 
- accessibility_autotag_preview(doc, page): Propose paragraph and heading tags for visible text blocks on one page. Returns page bounds, tentative roles and reasons. Does not change the PDF or claim acces
- accessibility_autotag_apply(doc): Write marked content, a Document structure element, paragraph tags and a parent tree for every text object in an untagged, text-only PDF. Refuses graphics, imag
- accessibility_check(all, categories, doc, pages, rules): Run the Accessibility Checker's full check (32 rules in 7 categories: document, page_content, forms, alternate_text, tables, lists, headings). Each rule is pass
- accessibility_report(all, categories, doc, pages, path, rules): Run the full check and write the accessibility report (HTML) to path; returns the results too. Takes the same options as accessibility_check.
- accessibility_review_record(after, all, before, path): Compare the same accessibility rules on two open versions of a PDF and write a JSON record to path. Includes document SHA-256 hashes, before/after rule statuses
- accessibility_review_save(decisions, doc, path, replace): Write a local JSON sidecar for an open PDF with rule-level human review decisions. The sidecar records the PDF SHA-256; replacing one tied to different bytes re
- accessibility_review_load(doc, path): Read a local review sidecar only when its recorded SHA-256 matches the open PDF. Returns the decisions without changing the PDF.
- accessibility_review_html(after, all, before, path): Compare two open versions of a PDF and write a self-contained HTML summary of the same evidence as accessibility_review_record: document hashes, outcome counts,
- accessibility_fix(doc, rule, value): Apply the checker's automatic fix for a rule: primary-language (value: the language, e.g. en-US), title (value: the title; default the current title or file nam
- accessibility_figures(doc): The tagged figures (Figure elements, through the role map) in document order: figure number, page, alternate text and where the figure is drawn (top-left-origin
- accessibility_set_alt(alt, decorative, doc, figure): Set a figure's alternate text (alt; empty or omitted clears it), or mark it decorative (decorative: true: its content becomes an artifact and the figure leaves 
- accessibility_tags(doc): List reachable indirect structure tags in document order with PDF object number, generation, nearest indirect parent, depth, page, type, title, actual text, alt
- accessibility_set_tag_property(doc, generation, object, property, value): Set or clear one property of a reachable indirect structure tag. Use object and generation from accessibility_tags. Properties: type, title, actual_text, altern
- accessibility_move_tag(anchor, anchor_generation, doc, generation, object, placement): Move a reachable indirect structure tag before or after a direct sibling in their parent's /K array, changing tagged reading order without changing page appeara
- form_merge_data(path, paths): Collect the field values of form data files (FDF, XFDF) or filled-in PDF forms into one CSV file at path: a column per field name, a row per file. Returns the r
- js_run(doc, field, script): Run Acrobat JavaScript in the document, as the JavaScript console does (or as push button `field`'s Mouse Up script when field is given; on a laid-out XFA form,
- js_document_scripts(doc): List the document-level JavaScripts (name and source), which define functions field scripts use.
- js_set_document_script(doc, name, script): Add or replace the document-level JavaScript `name` with `script`, or delete it (script omitted). Undoable.
- form_set_script(doc, event, field, script): Field Properties ▸ Run custom script: set field's JavaScript for event keystroke, format, validate or calculate (the field's actions; calculated fields join the
- doc_export_office(doc, path): Export a PDF ▸ Word (.docx), PowerPoint (.pptx, one slide per page), HTML (.html, one file with images inline) or RTF (.rtf), chosen by path's extension: text, 
- pdfa_verify(doc, level): Standards ▸ Verify PDF/A compliance: the PDF/A-2b or 3b rules the document breaks (ISO 19005 clause, message, page, whether Save as PDF/A can fix it), plus what
- print_readiness(doc): Verification only. Reports effective image resolution where each image is drawn (not against the page size), page boxes and bleed past the trim, output intents,

Find engine commands: `craft_mcp.py commands pdfcraft --grep <word>` (ids + parameter docs).
