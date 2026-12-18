# Loio

Skills that teach an AI agent to work with [Loio](https://loio.com), contract management software for small businesses: draft and edit agreements, prepare PDFs for signing, send documents for eSignature, and follow each one until it is signed.

## Install

```text
opencode plugin add 'github:loio-com/loio-agent-plugins#main::path:plugins/loio/opencode'
```

then sign in: run `/mcps` in OpenCode and select `Loio`, or run `opencode mcp auth Loio`.

## What it needs

The Loio connector, a remote MCP server at `https://api.loio.com/mcp`, signed in to your Loio account. The connector provides the tools; this plugin provides the workflows. The plugin adds the server to your client: sign in when the client asks, or from its MCP list. Where Loio is listed in your client's directory, install or connect it there: that listing has full access. A copy installed from the repository registers itself and may get fewer features.

The plugin runs one script, `index.js`: when OpenCode loads it, it registers the Loio server, the skills and the commands, and does nothing else. It reaches one host, `api.loio.com`: the Loio server, and the files an agent uploads to it or downloads from it.

## Skills

| Skill | Use it to |
|---|---|
| `loio-core` | Understand documents, signers, fields and signature requests, and pick the right skill. |
| `loio-create-document` | Write a new document with fillable fields, or upload a PDF or Word file. |
| `loio-edit-document` | Change wording, parties, signers and fields in a Loio editor document. |
| `loio-pdf-fields` | Place signature, date and text fields on a PDF. |
| `loio-send-for-signature` | Check a document is ready and send it to its signers. |
| `loio-track-signatures` | See who signed, remind, revoke, decline, and get the signed copy. |
| `loio-templates` | Find a legal template and start a document from it. |

## Try

- "Draft a mutual NDA between us and Acme Inc. and send it for signature."
- "Add signature and date fields to the lease PDF I uploaded."
- "Who still has to sign? Remind them."

The agent asks before anything that emails other people: sending, reminding, revoking and declining.

Help: [help.loio.com](https://help.loio.com/).

This folder is generated. To change it, edit the sources in the repository it comes from.
