# Working in this repository

Skills and plugins for the Loio connector. This file is for people and agents who change the repository. End users read `README.md`.

## Sources and generated files

Edit only the sources:

| Path | What |
|---|---|
| `metaplugin/plugin.meta.json` | Plugin name, version, descriptions, author, links. Every manifest and marketplace file is built from it. |
| `metaplugin/mcp.meta.json` | The MCP endpoint, the name clients show for it (`serverName`), the hosts a plugin reaches (`hosts`), and the OAuth addresses a client registers and signs in at. |
| `metaplugin/tools.json` | The tool names the Loio server offers. |
| `metaplugin/PLUGIN_README.md` | The README every plugin folder gets. `{{INSTALL}}` becomes that client's install lines, `{{CODE}}` the sentence on what code the plugin runs. |
| `metaplugin/opencode/index.js` | The script of the OpenCode plugin, copied as it is. OpenCode reads no manifest: the script registers the MCP server, the skills and the commands that the generated `manifest.json` lists. It is the only code a plugin ships, so keep it to that: no network calls, no writes, no hooks. |
| `skills/<name>/` | `SKILL.md`, `agents/openai.yaml`, `references/`. |
| `commands/*.md` | Slash commands (Claude, Cursor, OpenCode). OpenCode has no namespace for a plugin's commands, so there they are `/loio-setup` and `/loio-status`. |
| `rules/*.md` | Routing rule, re-headed for Cursor and Antigravity. |
| `assets/` | Logo files. |
| `LICENSE` | Copied into every plugin folder. |

`plugins/` and the four marketplace files (`.claude-plugin/`, `.agents/plugins/`, `.cursor-plugin/`, `.github/plugin/`) are generated. Never edit them by hand. OpenCode and Antigravity have no marketplace file: their plugins install from the folder.

After any change:

```bash
python3 scripts/build.py generate
python3 scripts/build.py validate
```

Commit the sources and the regenerated files together. CI runs `validate` and fails when generated files are stale.

## Writing skills

- **The tools are the authority.** Tool descriptions, `nextStep` texts and the connector's instructions come from the Loio server and change without a release of this repository. A skill adds what a single tool description cannot: the model, the order of calls across tools, what to check before an irreversible step, and behavior we observed. Do not restate a tool's parameters, statuses or error codes; point to the tool.
- **Every line costs the user tokens.** A skill's body is loaded whole each time it is used, and its description in every session. Before adding a line, check that the tools do not already say it. `validate` warns when a `SKILL.md` body passes 4,500 characters or a description 400.
- **Name tools by their bare name** in backticks (`send_envelope`). Clients add their own prefix. `validate` fails on a backticked name that looks like a Loio tool but is not in `metaplugin/tools.json`.
- **Say how you know.** Mark behavior you observed with the date you observed it, as in "(observed 2026-12-17)". Do not present a guess as a fact.
- **Keep the confirmation rules.** `send_envelope`, `remind_envelope_signers`, `revoke_envelope` and `decline_envelope` email other people. A skill must never tell an agent to call them without the confirmation their descriptions require.
- **No real data.** Examples use invented companies and `.example` addresses. Never paste a customer's document, name or email into a skill.
- **No secrets and no client ids, anywhere.** The plugins register themselves, so neither belongs in this repository.
- **Frontmatter stays simple.** `name` (equal to the folder name), `description` in double quotes (what the skill does and when to use it, at most 1024 characters, no angle brackets), `compatibility`, and `metadata.version` in quotes. The build script reads a small YAML subset on purpose, so that every agent's parser reads the same thing.
- **Who may start a skill is set once.** Skills are for the agent. `skills.userInvocable` in `metaplugin/plugin.meta.json` is `false`, and the generator adds to each copy of a `SKILL.md` the key that client uses to hide a skill from the user's menu: `user-invocable: false` for Claude and Copilot, `disable-slash-command: true` for Antigravity. Codex and Cursor document no such key (docs read 2026-12-17), and neither does OpenCode, whose skill keys decide what the model sees (docs read 2026-12-18). Do not write these keys in a source `SKILL.md`: `validate` refuses them.
- **A name should say the task.** Some clients list skills by name only.
- **Keep `SKILL.md` short** and move detail into `references/`, linked from the skill.

## Adding a skill

1. Create `skills/loio-<task>/SKILL.md` with the frontmatter above.
2. Add `agents/openai.yaml` with `interface.display_name` and `interface.short_description` (Codex shows them).
3. Add the skill to the table in `skills/loio-core/SKILL.md`, to `rules/loio-routing.md`, and to `README.md`.
4. Generate, validate, commit.

## When the Loio server changes

- A tool is added, renamed or removed: update `metaplugin/tools.json`, then fix what `validate` reports.
- A tool's behavior changes: re-check the skills that describe it. The observed-behavior notes carry dates for this reason.
- A link that an agent uploads to or downloads from moves to another host: add the host to `hosts` in `metaplugin/mcp.meta.json`. The Claude manifest declares the list as `network.hosts`. It is a declaration that `claude plugin validate` shows; it allows and blocks nothing. The other clients' manifests have no such field (docs read 2026-12-17).

## Releasing

1. Bump `version` in `metaplugin/plugin.meta.json` (and `metadata.version` in the skills you changed).
2. `python3 scripts/build.py generate`
3. `python3 scripts/build.py validate --release`
4. Where the tools exist, also run each client's own validator, for example `claude plugin validate plugins/loio/claude` and `agy plugin validate plugins/loio/antigravity`. OpenCode has none: put the path of `plugins/loio/opencode` in `plugins` of a scratch project's `opencode.json`, run `opencode mcp list` there and check that `Loio` is listed, then run `/loio-setup` in a session (loaded this way with OpenCode 2.3.0 on 2026-12-18).
5. Commit, then tag the commit `v` plus the version, for example `v0.1.0`, and push the tag. The Release workflow checks that the tag equals the version, builds one ZIP per plugin and attaches them to the GitHub release.
6. To build the same ZIPs on your machine, run `python3 scripts/build.py package` (or `package codex` for one). They go to `dist/`, which is not committed. Do not zip a folder inside `plugins/` by hand: `generate` empties that folder, and `validate` fails on a file it did not produce there.

## How a plugin connects to Loio

Every plugin ships the address of the Loio MCP server and nothing about a client. The user's tool registers itself the first time they sign in (dynamic client registration), so a copy installed from a checkout, a Git marketplace or a release ZIP works with no setup. `metaplugin/mcp.meta.json` holds the server's URL and the OAuth addresses a client registers and signs in at.

No client id and no secret goes into this repository. A plugin is a set of public files, and nothing in it identifies one client. `validate` fails when a key that looks like a client id or a secret appears in the meta files or in any generated JSON, and when `mcp.meta.json` holds a key it does not know.

Loio's own listings in a client's directory are prepared outside this repository.

To check a change to the server's addresses: edit the meta file, run `generate`, install the plugin locally, sign in once and call `get_account`, then commit the meta file and the regenerated `plugins/` folder together.
