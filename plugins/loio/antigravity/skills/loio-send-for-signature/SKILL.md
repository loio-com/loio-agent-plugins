---
name: loio-send-for-signature
description: "Send a Loio document for eSignature: check it is ready, confirm the recipients with the user, and create the signature request (envelope). Use when the user asks to send, get signed, request a signature on or resend a document, contract or PDF, to one person or several."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp).
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Send a document for signature

Read `loio-core` first. `send_envelope` emails real people and uses one of the plan's signature requests. Its description holds the rules of the call. This skill is what to check before it.

## Before sending

1. **Find the document** with `list_documents`. When several match, show them and ask.
2. **Read its signer roles** with `get_document`. Every role with a field, other than the account's own, is a recipient and needs a name and an email, from the role or from `signers` in this call. A document with no field for anyone but the account cannot be sent: add fields first, with `loio-edit-document` or, for a PDF, `loio-pdf-fields`.
3. **For an editor document, look for leftovers.** `ldoc_search` for `[LoioField` finds markers that stayed as text and would go out as visible text. `ldoc_read_threads` finds open comments and suggestions, which make `send_envelope` refuse the document: the user resolves them in Loio.
4. **Check the limit**: `get_usage_limits`, key `sign.requests`. With none left, say when it resets instead of calling.
5. **Confirm once**, as `send_envelope` describes: the document's name and every recipient with name, email and role. Skip the question only when the user's message already asked to send exactly this document to exactly these recipients.

Use the user's own words for `message`. Do not invent one.

## Who gets it

- **`signers` applies to this envelope only**, and it changes who is invited, never the text. A document whose text does not name the counterparty (their details are fields) can go to someone new with a different `signers` entry and no edit. When the text names the previous party, edit a copy first.
- **A copy keeps the original's roles**, names and emails included. Before sending a copy made for someone else, check that every recipient is the new party. Sent unchecked, it can invite the previous counterparty.
- **"Send it to Anna and Ben"** can mean two things. When the request does not settle which, ask once. Both sign the same copy: the document needs a role with fields for each, and one call makes one envelope. Each gets their own copy: one call per person, with that person in `signers`; each call is its own envelope and uses its own signature request.

## What tools cannot do

- **Set a signing order.** Without one in the document, everyone is invited at once. The user arranges an order in Loio.
- **Sign.** Every signer, the user included, signs on Loio's signing page. When the user's own role has fields, say that they still have to sign in Loio.
- **Change an envelope.** Revoke it, make the change, send again (`loio-track-signatures`).
