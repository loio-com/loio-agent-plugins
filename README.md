# Loio Agent Plugins

Skills and plugins that teach AI agents to work with [Loio](https://loio.com), contract management software for small businesses. With them an agent drafts and edits agreements, prepares PDFs for signing, sends documents for eSignature and follows each one until it is signed.

The skills work on top of the Loio connector, a remote MCP server at `https://api.loio.com/mcp`. The connector gives an agent the tools. The skills give it the workflows: which tools to chain, what to check before an email goes out, and how documents and signature requests relate.

The same skills ship as a plugin for Claude, ChatGPT and Codex, Cursor, GitHub Copilot and Antigravity.

## Skills

- **loio-core**: how documents, signers, fields and signature requests fit together, which skill fits a task, and the rules every task follows. The other skills build on it.
- **loio-create-document**: write a new document with a fillable field for every blank and signature, or upload a PDF or Word file.
- **loio-edit-document**: change wording, parties, signers and fields in a document written in the Loio editor.
- **loio-pdf-fields**: place signature, date, text and checkbox fields on a PDF and assign them to signers.
- **loio-send-for-signature**: check a document is ready, confirm the recipients, send it.
- **loio-track-signatures**: who signed, reminders, revoking, declining, signed copies, and correcting a contract that is already out.
- **loio-templates**: find one of Loio's legal templates and start a document from it.

## Install

Where Loio is listed in your client's plugin directory, install it from there. To install from this repository instead:

**Claude Code**

```text
claude plugin install loio --marketplace loio-com/loio-agent-plugins
```

or, inside Claude Code, `/plugin marketplace add loio-com/loio-agent-plugins` followed by `/plugin install loio@loio-agent-plugins`.

**Codex**

```text
codex plugin marketplace add loio-com/loio-agent-plugins
```

then turn on `loio` in the plugin list.

**GitHub Copilot** (Copilot CLI, and VS Code agent plugins)

```text
copilot plugin marketplace add loio-com/loio-agent-plugins
copilot plugin install loio@loio-agent-plugins
```

**Cursor**

Import this repository as a plugin marketplace, then install `loio`.

**Antigravity**

```text
agy plugin install ./plugins/loio/antigravity
```

from a checkout of this repository.

**From a ZIP**

Every [release](https://github.com/loio-com/loio-agent-plugins/releases) has one ZIP per client, named `loio-<client>-<version>.zip`, with the plugin's files at the ZIP's root. Download the one for your client and add it the way that client takes a plugin from a file or a folder: for example, upload it to your Claude organization's plugin library, or unzip it and pass the folder to `agy plugin install`.

## Connecting Loio

The skills need the Loio connector, signed in to your Loio account.

| Client | How Loio is connected |
|---|---|
| Claude (web, desktop, mobile, Cowork) | The Loio connector in Claude's connector directory. |
| ChatGPT and Codex | Loio in the plugin directory. |
| A plugin installed from this repository or from a release ZIP | The plugin adds the Loio server. Sign in once from the client's MCP list. |
| Any other MCP client | Add the server URL `https://api.loio.com/mcp` and sign in. |

Loio gives full access to its listings in a client's directory. A plugin installed from this repository or from a release ZIP, or a client that connects by the server URL, registers itself and may get fewer features.

After connecting, run `/loio:setup` (Claude Code, Cursor) or ask "check my Loio connection".

## Using it

Ask in your own words:

- "Draft a mutual NDA between us and Acme Inc. and send it to legal@acme.example."
- "Add signature and date fields to the lease PDF I uploaded, for me and the tenant."
- "Who still has to sign? Remind them."
- "The fee in the contract I sent to Dana is wrong. Fix it to 4,800 and send it again."
- "Find a residential lease template for California."

The agent asks before anything that emails other people: sending, reminding, revoking and declining.

## What is in each plugin

| | Claude | Codex | Cursor | Copilot | Antigravity |
|---|---|---|---|---|---|
| Skills (7) | yes | yes | yes | yes | yes |
| Skills hidden from your slash menu | yes | no | no | yes | yes |
| Commands (`setup`, `status`) | yes | no | yes | no | no |
| Routing rule | no | no | yes | no | yes |
| Loio MCP server definition | yes | yes | yes | yes | yes |
| Network hosts declared in the manifest | yes | no | no | no | no |

The skills are for the agent, which loads them when a task calls for one. Where a client has a setting for it, they are kept out of your slash menu; the commands are what you run yourself.

The plugins run no code of their own and reach one host, `api.loio.com`: the Loio server, and the files an agent uploads to it or downloads from it.

## Contributing

Everything under `plugins/` and the four marketplace files are generated from `metaplugin/`, `skills/`, `commands/`, `rules/` and `assets/`. Change the sources, then:

```bash
python3 scripts/build.py generate
```

```bash
python3 scripts/build.py validate
```

[AGENTS.md](AGENTS.md) explains the layout and how to change or add a skill.

## Help

[help.loio.com](https://help.loio.com/) or support@loio.com.

## License

[MIT](LICENSE)
