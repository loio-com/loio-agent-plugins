---
name: loio-pdf-fields
description: "Prepare a PDF in Loio for signing: add, move, reassign or remove signature, date, text and checkbox fields and the signers who fill them. Use when the user wants a PDF signed or its fields placed or fixed, or asks to change a PDF's text."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp). Precise placement works best with a shell and a PDF library; without one, page images are used.
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Fields on a PDF

Read `loio-core` first. This skill is for documents whose `lastRevision.type` is `pdf`. An editor document holds its fields in its text: `loio-edit-document`.

## Steps

1. `read_pdf_fields`: the `revisionId` that `pdf_edit` needs, the signers, each page's size in points, and the fields already there.
2. If the user did not say who signs, ask once. The user's own party takes the account's email (from `get_account`) in its `signer_add`, so that Loio treats that signer as the user.
3. Find where each field goes: next section.
4. One `pdf_edit` call with every op, signers before their fields. The tool's description and schema are the reference.
5. Verify with `read_pdf_fields`. Page images do not draw empty fields, so an image cannot confirm a placement (observed 2026-12-17).
6. Reply as `nextStep` says.

## Finding positions

`pdf_edit` describes the coordinates and the two ways to look at a page: the PDF itself with your own tools, or page images. `read_document_file` with `text` shows first which labels exist and on which page. What is left to you:

- **Page numbers.** A PDF downloaded for some pages holds only those pages. Pass the document's own page number to `field_add`, not the index in the downloaded file.
- **Origin.** `top` is measured from the page's top edge. A library that reports `top`, such as pdfplumber, gives it directly. One that counts y up from the bottom needs `top = page height - y`.
- **A label followed by a line** (`Signature: ________`). `left`: a few points right of the label. `top`: the line's y less the field's height, so that the field stands on the line. `width`: the blank's length, when it is shorter than the default.
- **Height.** The defaults (48 for signature and initials, 28 for text, date and checkbox) are too tall for a tightly spaced form: pass a `height` no larger than the gap to the text line above.

## When the wording is wrong

Tools cannot change a PDF's text. Give the user both options and let them choose:

1. Edit it in Loio's PDF editor, if their plan includes it (`get_account` shows `billing.features.pdf.contentEdit`).
2. Have you rewrite it as a new editor document with `loio-create-document`, from the text `read_document_file` returns. That is a new document with a different layout, not an edited PDF.

## When something fails

- `pdf_edit` refuses the `revisionId`: a newer version was saved since you read. Read the fields again and rebuild the ops.
- A field sits off its line: move it with `field_update` (`left`, `top`) instead of removing and adding it.
- An envelope already sent keeps the fields it was sent with (see `loio-core`).
