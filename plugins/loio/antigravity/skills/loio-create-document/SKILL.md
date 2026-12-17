---
name: loio-create-document
description: "Create a document in Loio: draft a contract, NDA, agreement, letter or form with a fillable field for every blank and signature, or upload a PDF or Word file. Use when the user asks to draft, write, create, prepare or upload a document."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp). Uploading by curl needs a shell that can reach api.loio.com; without one the user uploads through a browser link.
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Create a document in Loio

Read `loio-core` first.

| The user has | Do |
|---|---|
| An idea ("an NDA with Acme") | Draft it, below. For a kind of document Loio has templates for, the connector's instructions say to check `list_templates` first and let the user choose: `loio-templates`. |
| A file (PDF, Word, ODT, RTF, Markdown) | Upload it, below. |
| A Loio document that is nearly right | `copy_document`, kept editable, then `loio-edit-document`. Do not redraft it. |

## Draft

1. Call `list_document_field_types` once and follow its `nextStep`. It holds Loio's current drafting rules: what to ask the user, in one message; how to write a field marker; how to number the parties; what to pass as `signers`.
2. Write the Markdown so that it survives import (observed 2026-12-17):
   - The title is one `#` heading; sections are `##`.
   - Every blank is a field marker. A run of underscores imports with stray bold and italic marks.
   - A marker with single quotes, or with a type a draft cannot hold such as `checkbox`, stays in the document as text.
   - A line that is bold from start to end becomes a heading. Two trailing spaces (a hard line break) become two paragraphs.
   - A two-column table becomes side-by-side columns without borders, which suits a two-party signature block. A three-column table stays a table, with equal widths.
3. Upload: `create_document_upload` with `signers`, then its `curlCommand` or `browserUploadUrl`, then `finalize_document_upload` until it stops answering `pending`. Each `nextStep` says what comes next. `expired` means the reservation ran out: start again from `create_document_upload`.
4. Check the result before anything is sent:
   - `fieldMarkersLeftAsText` is set: some markers stayed as text. Repair them with `loio-edit-document`.
   - The signer roles and their field counts in the answer should match the markers you wrote.
   - A date the user gave becomes a date field with a `value`. This was checked on 2026-12-17 only with the user as party 1: when the user is not a signer, read the document back and make sure the date is there.

A document meant for reuse ("an NDA I can send to every contractor") keeps the counterparty's name and details as fields of their party, not as text. Then one document serves everyone, and `loio-send-for-signature` names the recipient at each send.

## Upload an existing file

`create_document_upload` without `signers`, the upload, then `finalize_document_upload`. Its description lists the accepted types and limits. Then:

- A Word, ODT or RTF file becomes an `ldoc`. Its typed blanks (`Signature: ______`) stay text and it has no signers yet (observed 2026-12-17): add both with `loio-edit-document` before sending.
- A PDF stays a `pdf`: add signers and fields with `loio-pdf-fields`. Its text cannot be changed through tools.

## Afterwards

- Sending is a separate step with its own confirmation (`loio-send-for-signature`). Go straight on to it only when the request already asked to send.
- A new draft comes in as US Letter, Times, page numbers bottom right (observed 2026-12-17). `ldoc_edit` with a `settings_update` op changes that.
