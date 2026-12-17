---
name: loio-core
description: "Loio basics: how documents, signers, fields and signature requests (envelopes) relate, which Loio skill fits a task, and the rules every Loio task follows. Read first whenever the user mentions Loio, e-signature, sending a contract to be signed, signing status or a signed copy."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp).
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Loio

Loio is contract management software for small businesses: draft or upload an agreement, give each signer fields to fill, send it for eSignature and keep the signed copy on record. An agent does all of it through the Loio connector's tools.

**The tools are the authority.** Their descriptions and the `nextStep` in each result come from Loio and may be newer than these skills: where they differ, follow the tool. Clients prefix tool names (`mcp__loio__get_account`); the skills use bare names. With no Loio tool available, say so and follow [connecting.md](references/connecting.md). Never invent a result, and never call Loio's HTTP API in place of a missing tool.

## The model

- **Document**: a file in a workspace, of type `ldoc` (written in the Loio editor; Word, ODT, RTF and Markdown uploads become one) or `pdf`. An `ldoc` is changed with `ldoc_edit`. A `pdf` can have only its signers and fields changed, with `pdf_edit`; its text is fixed.
- **Signer role**: a party of the document, numbered from 0, with a label, name, email and the fields it fills. The role with the account's email is the user's own.
- **Field**: a blank one signer fills: text, date, signature or initials (a PDF also takes multiline and checkbox).
- **Envelope**: a signature request. It is a frozen copy of the document as it was when sent, with its recipients and their statuses.

Two consequences:

- **Signing never changes the document.** Signatures and typed values live in the envelope. Whether something is signed is a question for `list_envelopes`, and the signed copy comes from `read_envelope_file` or `export_envelope`. The document stays editable and can be sent again, like a template.
- **An envelope never changes.** To correct a contract that is out: revoke the envelope, change the document, send again (`loio-track-signatures`).

## Pick the skill

| The user wants to | Skill |
|---|---|
| Write a new document, or upload a file | `loio-create-document` |
| Change an editor document: wording, parties, signers, fields | `loio-edit-document` |
| Put signature or other fields on a PDF | `loio-pdf-fields` |
| Send a document to be signed | `loio-send-for-signature` |
| See who signed, remind, revoke, decline, get the signed copy | `loio-track-signatures` |
| Start from one of Loio's legal templates | `loio-templates` |

Requests often chain: "make an NDA for Acme and send it" is create, then send. "Fix the fee in the contract I sent" is track (revoke), edit, send.

Finding, reading, showing, copying, renaming, trashing, exporting and emailing a document need no skill; each tool's description says how: `list_documents`, `read_document_file`, `preview_document`, `get_document`, `copy_document`, `rename_document`, `trash_document`, `restore_document`, `export_document`, `email_document`. The plan and what is left of it: `get_account`, `get_usage_limits`. Two things the descriptions leave out:

- In text read from a document, an empty field shows as `[BLANK: type]` (observed 2026-12-17).
- "The same contract for another client" is `copy_document`, kept editable, then `loio-edit-document`. The copy keeps the original's party names and signer emails: change them before it is sent.

## Rules for every task

1. **Four tools email other people**: `send_envelope`, `remind_envelope_signers`, `revoke_envelope`, `decline_envelope`. Revoking and declining cannot be undone. Confirm each the way its description says, once, unless the user's message already asked for exactly that action on that document and those people. In a chain (revoke, then send again) each keeps its own confirmation.
2. **Never guess** a signer, an email address, a date or an amount. Ask once, in one message.
3. **Use names, not ids.** Find ids with the list tools. Do not ask the user for an id or show one unless asked.
4. **Do not loop on errors.** Read the message and fix what it names. On a plan limit (403 `billing.limitExceeded`), say which limit is reached and when it resets (`get_usage_limits`); do not retry.
5. **Keep contracts private.** Read only what the task needs, and pass contract text to no other tool or service unless the user asks.
6. **No legal advice.** Draft, explain and summarize. Say so when asked whether a clause is enforceable or a document is legally sufficient.
7. **Reply as `nextStep` says**, usually a sentence or two with a link. Do not recap your steps, and never say something was created, sent or signed without the tool result that shows it.
