---
name: loio-track-signatures
description: "Follow and manage Loio signature requests (envelopes): who signed, what is still out or waits for the user, reminders, revoking, declining, the signed copy and its audit trail, and correcting a contract already sent. Use for any question about signing status or a signed document."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp).
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Track and manage signature requests

Read `loio-core` first. Everything about signing is answered from envelopes, never from the document.

## Find and report

`list_envelopes` describes its filters, what each status means and the row to show for each envelope. Typical questions:

- **"Did Dana sign?"** `recipient: "Dana"`. Answer from her signer status and date.
- **"What's still out?"** `statuses: ["pending"]`. **"What expires soon?"** The same, sorted by expiry.
- **"What's waiting on me?"** `type: "incoming"` with `statuses: ["pending"]`; keep the envelopes where the signer marked `isMe` is `pending` or `visited`. The user signs in Loio. Tools cannot sign.
- **"Someone declined."** Say who, and give their reason in their words.
- **"It expired."** An expired envelope cannot be extended or reopened: send the document again.

## Act

Each of these emails people. Before calling, confirm the way the tool's description says (`loio-core`, rule 1).

- **Remind**: `remind_envelope_signers`, only when the user asks. It reminds every signer whose turn has come, not one of them. When the user named one person and others are pending too, say who else will be emailed before calling.
- **Cancel a request the user sent**: `revoke_envelope`. It cannot be undone.
- **Refuse a request the user received**: `decline_envelope`, with the user's reason. It cannot be undone.

## The copy inside an envelope

`read_envelope_file` reads it, `export_envelope` gives a download link (`withHistory: true` adds the audit trail), and `email_envelope` sends it to the user's own address. Until the envelope is finalized they give the document as it was sent, without signatures; afterwards, the signed copy. Say which one the user is getting. For an envelope the user only received, this is the only way to read the document.

## Correct a contract that is already out

1. Find the envelope. If someone has already signed, tell the user before revoking: the new request is a new envelope, and that person will be asked to sign again.
2. `revoke_envelope`, after its confirmation.
3. Fix the document: `loio-edit-document`, or `loio-pdf-fields` for the fields of a PDF. A PDF's wording cannot be changed through tools.
4. Send again with `loio-send-for-signature`: a new invite, a new confirmation, and another signature request from the plan.

When the mistake was the recipient and not the text, skip step 3 and send again with the right person in `signers`.
