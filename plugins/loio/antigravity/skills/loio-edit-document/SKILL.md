---
name: loio-edit-document
description: "Edit a Loio editor document (type ldoc): change wording, terms, parties, amounts or dates; add or fix signers and fields; turn typed blanks into fields; read comments and suggestions. Use to change, fix or update a Loio document, or to adapt a copy for another party. For a PDF use loio-pdf-fields."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp).
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Edit a Loio editor document

Read `loio-core` first. This skill is for documents whose `lastRevision.type` is `ldoc`. A `pdf` goes to `loio-pdf-fields`.

## Read, then edit

Read with `ldoc_read` (a short document), or with `ldoc_outline` and then `ldoc_read_blocks` (a long one). `ldoc_search` finds a phrase and returns the ids of its blocks. Edit with one `ldoc_edit` call that holds every op of the change, and name the version in the user's terms ("Fee raised to USD 5,000"). The tool's description and schema are the reference; worked JSON is in [ldoc-edit-recipes.md](references/ldoc-edit-recipes.md).

What the schema does not make obvious (observed 2026-12-17):

- **`text_replace` writes plain text.** Replace a bold company name and the new one is not bold: follow with `text_format`.
- **Selecting a whole block replaces its fields too**, without a warning. In a block that holds a field, select only the phrase you are changing.
- **`field_update` replaces the field whole.** Send its complete `config`, and its `value` when that should stay.
- **A phrase must occur once in its block.** When it occurs twice, select a range between two anchors instead.
- **After a failed op, do not resend the ops that applied.** They wait unsaved. Send the corrected op and the skipped ones, or `ops: []`, with the same `version`. Finish this before sending for signature: `send_envelope` saves the live document first, so the unsaved ops would go out with it.

## Common jobs

- **Change a term.** `ldoc_search` for the wording, then one `text_replace` on the phrase.
- **Rename a party everywhere.** `ldoc_search` the old name; one `text_replace` per matching block, with `text_format` where it was bold; `signer_update` for the role's label, name and email; then search again and expect no match. Do this on every copy made for a new party: `copy_document` keeps the original's names and signer emails.
- **Prepare an uploaded Word file for signing.** It arrives with no signers and with its typed blanks as text. In one call: a `signer_add` for each party (the user's own party takes the account's email, from `get_account`), then a `field_insert` over each blank (recipe).
- **Repair leftover field markers.** `ldoc_search` for `[LoioField`, check that each match is a real marker, then `field_insert` over the marker's range (recipe). Leave literal examples and uncertain text alone.
- **Add a signer.** `signer_add` with a `ref` key, a block for their signature line, and a `field_insert` that names the signer by that key, all in one call (recipe).
- **Fill the user's own blanks.** Only a text or date field of the account's own signer takes a `value`, and only when the account owns the document. Other parties fill theirs when they sign.
- **Page setup.** `settings_update`. Changing the page format can resize tables.

## Comments and suggestions

`ldoc_read_threads` lists them with their authors. Tools cannot resolve a thread, and `send_envelope` refuses a document with unresolved ones: tell the user which are open so they can resolve them in Loio.

## Afterwards

Say what changed in one sentence, with the link from `get_document` as `[Open in Loio](url)`. Envelopes already sent keep the text they were sent with (see `loio-core`).
