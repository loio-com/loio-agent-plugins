#!/usr/bin/env python3
"""Generate and validate the Loio agent plugins.

    python3 scripts/build.py generate            rebuild plugins/ and the marketplace files
    python3 scripts/build.py validate            check the sources and that generated files are current
    python3 scripts/build.py validate --release  also fail on anything left to fill before publishing
    python3 scripts/build.py package             write a ZIP of every plugin into dist/
    python3 scripts/build.py package codex       write the ZIP of one plugin

Sources are metaplugin/, skills/, commands/, rules/ and assets/. Everything under
plugins/ and the four marketplace files is generated: change the sources and run
generate. Standard library only. The one script a plugin ships, OpenCode's, is a
source too (metaplugin/opencode/index.js) and is copied as it is.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PROVIDERS = ("claude", "codex", "cursor", "copilot", "antigravity", "opencode")
IGNORED_FILES = {".DS_Store", "Thumbs.db"}
MARKETPLACE_FILES = (
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
    ".cursor-plugin/marketplace.json",
    ".github/plugin/marketplace.json",
)

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
# The MCP server's key in each client's config. Clients show it as the connector's name.
SERVER_NAME_RE = re.compile(r"^[A-Za-z0-9]+([_-][A-Za-z0-9]+)*$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
# A host a plugin reaches: an exact name or `*.example.com`. No scheme, port or path.
HOST_RE = re.compile(r"^(\*\.)?([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")
SECRET_KEY_RE = re.compile(r"secret|password|private_?key|(?:^|[a-z_])token$", re.IGNORECASE)
# A key that would hold an OAuth client id. Every plugin here registers itself, so none belongs.
CLIENT_ID_KEY_RE = re.compile(r"client_?id$", re.IGNORECASE)
# What metaplugin/mcp.meta.json may hold.
MCP_META_KEYS = ("$comment", "serverName", "url", "hosts", "authorizationUrl", "tokenUrl", "registrationUrl")
DIST = "dist"  # where `package` writes; not committed
LISTING_NAME_MAX = 30  # displayName and shortDescription in OpenAI's plugin directory
LISTING_PROMPT_MAX = 128  # each starter prompt there
# A skill costs tokens every time it loads. Past these sizes validate warns.
SKILL_BODY_MAX = 4500
SKILL_DESCRIPTION_MAX = 400
# The frontmatter line that hides a skill from the user's menu while the agent can still
# load it by itself. Each client has its own key; Codex, Cursor and OpenCode document none.
HIDE_SKILL_FROM_USERS = {
    "claude": "user-invocable: false",
    "copilot": "user-invocable: false",
    "antigravity": "disable-slash-command: true",
}
# OpenCode reads no manifest: its plugin is a package whose script registers the parts.
OPENCODE_SCRIPT = "metaplugin/opencode/index.js"
# What a plugin folder's README says about code it runs. Only OpenCode's plugin runs any.
RUNS_NO_CODE = "The plugin runs no code of its own."
RUNS_ONE_SCRIPT = (
    "The plugin runs one script, `index.js`: when OpenCode loads it, it registers the Loio server, "
    "the skills and the commands, and does nothing else."
)
# Keys that say who may start a skill. The generator writes them; a source SKILL.md must not.
INVOCATION_KEYS = ("user-invocable", "disable-slash-command", "disable-model-invocation")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
BACKTICK_RE = re.compile(r"`([a-z]+(?:_[a-z]+)+)`")
# A backticked snake_case word that starts like a Loio tool must be a real tool.
TOOL_PREFIX_RE = re.compile(
    r"^(ldoc|pdf|list|get|send|read|export|email|create|finalize|use|copy|rename|"
    r"trash|restore|preview|revoke|decline|remind)_"
)
# Words that start like a tool name but are something else (error codes and the like).
NOT_TOOLS = {"pdf_password_protected"}


# --------------------------------------------------------------------------- helpers


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def clean(value):
    """Drop null values and $comment keys, recursively."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if v is not None and k != "$comment"}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def dump_json(obj) -> bytes:
    return (json.dumps(clean(obj), indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def source_files(folder: Path) -> dict[str, bytes]:
    """Every file under folder, keyed by its path relative to folder."""
    files: dict[str, bytes] = {}
    if not folder.is_dir():
        return files
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.name not in IGNORED_FILES:
            files[path.relative_to(folder).as_posix()] = path.read_bytes()
    return files


def parse_frontmatter(text: str, where: str) -> tuple[dict, str]:
    """Parse the small YAML subset the sources use: `key: value` lines, one nested level.

    Values are double-quoted strings (JSON escapes), true/false, or plain text that
    holds no ': ' and no ' #'. Anything else is refused, so that every agent's YAML
    parser reads the same thing this script does.
    """
    if not text.startswith("---\n"):
        raise ValueError(f"{where}: must start with a '---' frontmatter block")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{where}: frontmatter block is not closed")
    data: dict = {}
    parent: str | None = None
    for raw in text[4:end].split("\n"):
        if not raw.strip():
            continue
        match = re.match(r"^( {2})?([A-Za-z0-9_-]+):(?:\s+(.*))?$", raw)
        if not match:
            raise ValueError(f"{where}: cannot read frontmatter line: {raw!r}")
        nested, key, value = match.group(1), match.group(2), match.group(3)
        if nested:
            if parent is None:
                raise ValueError(f"{where}: indented line without a parent key: {raw!r}")
            data[parent][key] = parse_scalar(value or "", where)
        elif value is None or value == "":
            data[key] = {}
            parent = key
        else:
            data[key] = parse_scalar(value, where)
            parent = None
    return data, text[end + 5 :]


def parse_scalar(value: str, where: str):
    value = value.strip()
    if value.startswith('"'):
        try:
            return json.loads(value)
        except json.JSONDecodeError as error:
            raise ValueError(f"{where}: bad quoted value {value!r}: {error}") from error
    if value in ("true", "false"):
        return value == "true"
    if ": " in value or " #" in value or value[:1] in "[{&*!|>'%@`":
        raise ValueError(f"{where}: put this value in double quotes: {value!r}")
    return value


def yaml_quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


# --------------------------------------------------------------------------- generation


def load_meta() -> tuple[dict, dict, dict]:
    meta = ROOT / "metaplugin"
    return (
        read_json(meta / "plugin.meta.json"),
        read_json(meta / "mcp.meta.json"),
        read_json(meta / "tools.json"),
    )


def manifest_base(plugin: dict) -> dict:
    repo = plugin.get("repository")
    return {
        "name": plugin["name"],
        "displayName": plugin["displayName"],
        "description": plugin["description"],
        "version": plugin["version"],
        "author": plugin["author"],
        "homepage": plugin.get("homepage"),
        "repository": f"https://github.com/{repo}" if repo else None,
        "license": plugin.get("license"),
        "keywords": plugin["keywords"],
    }


def without(manifest: dict, *keys: str) -> dict:
    return {k: v for k, v in manifest.items() if k not in keys}


def prefixed(prefix: str, files: dict[str, bytes]) -> dict[str, bytes]:
    return {f"{prefix}/{path}": data for path, data in files.items()}


def skill_files(plugin: dict, provider: str) -> dict[str, bytes]:
    """The skills as a provider gets them: the sources, plus that client's key that keeps
    users from calling a skill directly when `skills.userInvocable` is false."""
    files = source_files(ROOT / "skills")
    line = HIDE_SKILL_FROM_USERS.get(provider)
    if line is None or plugin.get("skills", {}).get("userInvocable", True):
        return files
    for path, data in files.items():
        if path.count("/") == 1 and path.endswith("/SKILL.md"):
            text = data.decode("utf-8")
            end = text.find("\n---\n", 4)
            if text.startswith("---\n") and end != -1:
                files[path] = (text[:end] + "\n" + line + text[end:]).encode("utf-8")
    return files


def plugin_assets() -> dict[str, bytes]:
    return {p: d for p, d in source_files(ROOT / "assets").items() if not p.lower().endswith(".md")}


def install_lines(plugin: dict, mcp: dict, provider: str) -> str:
    """The install section of a provider folder's README."""
    name = plugin["name"]
    market = plugin["marketplace"]["name"]
    repo = plugin.get("repository") or f"OWNER/{market}"
    if provider == "claude":
        return f"```text\nclaude plugin install {name} --marketplace {repo}\n```"
    if provider == "codex":
        return f"```text\ncodex plugin marketplace add {repo}\n```\n\nthen turn on `{name}` in the plugin list."
    if provider == "copilot":
        return f"```text\ncopilot plugin marketplace add {repo}\ncopilot plugin install {name}@{market}\n```"
    if provider == "cursor":
        return f"Import `https://github.com/{repo}` as a plugin marketplace in Cursor, then install `{name}`."
    if provider == "opencode":
        server = mcp["serverName"]
        return (
            f"```text\nopencode plugin add 'github:{repo}#main::path:plugins/{name}/opencode'\n```\n\n"
            f"then sign in: run `/mcps` in OpenCode and select `{server}`, or run `opencode mcp auth {server}`."
        )
    return f"```text\nagy plugin install ./plugins/{name}/antigravity\n```\n\nfrom a checkout of `https://github.com/{repo}`."


def common_files(plugin: dict, mcp: dict, provider: str) -> dict[str, bytes]:
    """Files every provider folder carries: its README, and the license once there is one."""
    readme = (ROOT / "metaplugin" / "PLUGIN_README.md").read_text(encoding="utf-8")
    readme = readme.replace("{{INSTALL}}", install_lines(plugin, mcp, provider))
    readme = readme.replace("{{CODE}}", RUNS_ONE_SCRIPT if provider == "opencode" else RUNS_NO_CODE)
    files = {"README.md": readme.encode("utf-8")}
    license_file = ROOT / "LICENSE"
    if license_file.is_file():
        files["LICENSE"] = license_file.read_bytes()
    return files


def render_rules(style: str) -> dict[str, bytes]:
    """Rules are written once in rules/*.md and re-headed for each client."""
    out: dict[str, bytes] = {}
    for path in sorted((ROOT / "rules").glob("*.md")):
        data, body = parse_frontmatter(path.read_text(encoding="utf-8"), f"rules/{path.name}")
        description = data.get("description", "")
        if style == "cursor":
            head = f"---\ndescription: {yaml_quote(description)}\nalwaysApply: false\n---\n"
            out[f"rules/{path.stem}.mdc"] = (head + body).encode("utf-8")
        else:
            head = f"---\ntrigger: model_decision\ndescription: {yaml_quote(description)}\n---\n"
            out[f"rules/{path.stem}.md"] = (head + body).encode("utf-8")
    return out


def build_claude(plugin: dict, mcp: dict) -> dict[str, bytes]:
    ui = plugin["interface"]
    manifest = manifest_base(plugin)
    manifest["supportUrl"] = ui.get("supportURL")
    manifest["privacyPolicyUrl"] = ui.get("privacyPolicyURL")
    manifest["termsOfServiceUrl"] = ui.get("termsOfServiceURL")
    # A declaration, not a switch: Claude's manifest reference says `claude plugin validate`
    # lists these hosts and that the field allows or blocks nothing (Claude Code 2.1.328 or later).
    if mcp.get("hosts"):
        manifest["network"] = {"hosts": mcp["hosts"]}
    manifest["skills"] = "./skills/"
    manifest["commands"] = "./commands/"
    files = {".claude-plugin/plugin.json": dump_json(manifest)}
    files.update(common_files(plugin, mcp, "claude"))
    files.update(prefixed("skills", skill_files(plugin, "claude")))
    files.update(prefixed("commands", source_files(ROOT / "commands")))
    # Claude's directory takes the listing icon once, at first submission.
    if ui.get("logo"):
        files[".claude-plugin/icon.png"] = (ROOT / ui["logo"]).read_bytes()
    files[".mcp.json"] = dump_json({"mcpServers": {mcp["serverName"]: {"type": "http", "url": mcp["url"]}}})
    return files


def build_codex(plugin: dict, mcp: dict) -> dict[str, bytes]:
    ui = plugin["interface"]
    manifest = without(manifest_base(plugin), "displayName")
    manifest["skills"] = "./skills/"
    manifest["mcpServers"] = "./.mcp.json"
    auth = {
        "type": "oauth",
        "authorizationUrl": mcp.get("authorizationUrl"),
        "tokenUrl": mcp.get("tokenUrl"),
        "registrationUrl": mcp.get("registrationUrl"),
        "client": {"mode": "dcr"},
    }
    # OpenAI's example of a Codex `.mcp.json` gives a remote server a url and no transport type.
    server = {"url": mcp["url"], "extensions": {"com.openai": {"auth": auth}}}
    files = {".mcp.json": dump_json({"mcpServers": {mcp["serverName"]: server}})}
    manifest["interface"] = {
        "displayName": plugin["displayName"],
        "shortDescription": plugin["shortDescription"],
        "longDescription": plugin["description"],
        "developerName": ui.get("developerName"),
        "category": plugin["category"].capitalize(),
        "capabilities": ui.get("capabilities", []),
        "websiteURL": ui.get("websiteURL"),
        "supportURL": ui.get("supportURL"),
        "privacyPolicyURL": ui.get("privacyPolicyURL"),
        "termsOfServiceURL": ui.get("termsOfServiceURL"),
        "defaultPrompt": ui.get("defaultPrompts", [])[:3],
        "brandColor": ui.get("brandColor"),
        "composerIcon": f"./{ui['composerIcon']}" if ui.get("composerIcon") else None,
        "logo": f"./{ui['logo']}" if ui.get("logo") else None,
    }
    files[".codex-plugin/plugin.json"] = dump_json(manifest)
    files.update(common_files(plugin, mcp, "codex"))
    files.update(prefixed("skills", skill_files(plugin, "codex")))
    files.update(prefixed("assets", plugin_assets()))
    return files


def build_cursor(plugin: dict, mcp: dict) -> dict[str, bytes]:
    manifest = manifest_base(plugin)
    # The marketplace turns a relative logo path into a raw.githubusercontent.com URL
    # inside the plugin's folder, so the file ships with the plugin (docs read 2026-12-18).
    manifest["logo"] = plugin["interface"].get("logo")
    manifest["skills"] = "./skills/"
    manifest["commands"] = "./commands/"
    manifest["rules"] = "./rules/"
    files = {".cursor-plugin/plugin.json": dump_json(manifest)}
    files.update(common_files(plugin, mcp, "cursor"))
    files.update(prefixed("skills", skill_files(plugin, "cursor")))
    files.update(prefixed("commands", source_files(ROOT / "commands")))
    files.update(render_rules("cursor"))
    files.update(prefixed("assets", plugin_assets()))
    files["mcp.json"] = dump_json({"mcpServers": {mcp["serverName"]: {"url": mcp["url"]}}})
    return files


def build_copilot(plugin: dict, mcp: dict) -> dict[str, bytes]:
    manifest = without(manifest_base(plugin), "keywords")
    manifest["skills"] = "./skills/"
    files = {".github/plugin/plugin.json": dump_json(manifest)}
    files.update(common_files(plugin, mcp, "copilot"))
    files.update(prefixed("skills", skill_files(plugin, "copilot")))
    server = {"type": "http", "url": mcp["url"], "tools": ["*"]}
    files[".mcp.json"] = dump_json({"mcpServers": {mcp["serverName"]: server}})
    return files


def build_antigravity(plugin: dict, mcp: dict) -> dict[str, bytes]:
    ui = plugin["interface"]
    manifest = {"$schema": "https://antigravity.google/schemas/v1/plugin.json"}
    manifest.update(manifest_base(plugin))
    manifest["logo"] = f"./{ui['logo']}" if ui.get("logo") else None
    files = {"plugin.json": dump_json(manifest)}
    files.update(common_files(plugin, mcp, "antigravity"))
    files.update(prefixed("skills", skill_files(plugin, "antigravity")))
    files.update(render_rules("antigravity"))
    files.update(prefixed("assets", plugin_assets()))
    files["mcp_config.json"] = dump_json({"mcpServers": {mcp["serverName"]: {"serverUrl": mcp["url"]}}})
    return files


def build_opencode(plugin: dict, mcp: dict) -> dict[str, bytes]:
    """A package for `opencode plugin add`. Its script reads manifest.json and registers
    the MCP server, the skills and the commands, which OpenCode takes from no manifest."""
    name = plugin["name"]
    repo = plugin.get("repository")
    package = {
        "name": f"opencode-{name}",
        "version": plugin["version"],
        "description": plugin["description"],
        "keywords": plugin["keywords"],
        "homepage": plugin.get("homepage"),
        "repository": (
            {"type": "git", "url": f"git+https://github.com/{repo}.git", "directory": f"plugins/{name}/opencode"}
            if repo
            else None
        ),
        "license": plugin.get("license"),
        "author": plugin["author"],
        "type": "module",
        "exports": {".": "./index.js"},
        "files": ["index.js", "manifest.json", "skills", "commands"],
        "dependencies": {"@opencode/plugin": "latest"},
    }
    skills = []
    for folder in sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()):
        data, _ = parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"), f"skills/{folder.name}/SKILL.md")
        skills.append({"id": folder.name, "description": data.get("description", "")})
    commands = []
    for path in sorted((ROOT / "commands").glob("*.md")):
        data, _ = parse_frontmatter(path.read_text(encoding="utf-8"), f"commands/{path.name}")
        # OpenCode has no namespace for a plugin's commands, so the plugin's name goes in front.
        commands.append(
            {"name": f"{name}-{path.stem}", "description": data.get("description", ""), "file": f"commands/{path.name}"}
        )
    manifest = {
        "id": name,
        "server": {"name": mcp["serverName"], "url": mcp["url"]},
        "skills": skills,
        "commands": commands,
    }
    files = {
        "package.json": dump_json(package),
        "manifest.json": dump_json(manifest),
        "index.js": (ROOT / OPENCODE_SCRIPT).read_bytes(),
    }
    files.update(common_files(plugin, mcp, "opencode"))
    files.update(prefixed("skills", skill_files(plugin, "opencode")))
    files.update(prefixed("commands", source_files(ROOT / "commands")))
    return files


# Every builder writes the Loio server's URL and nothing about a client: the user's tool
# registers itself the first time they sign in (dynamic client registration).
BUILDERS = {
    "claude": build_claude,
    "codex": build_codex,
    "cursor": build_cursor,
    "copilot": build_copilot,
    "antigravity": build_antigravity,
    "opencode": build_opencode,
}


def build_marketplaces(plugin: dict) -> dict[str, bytes]:
    name = plugin["name"]
    market = plugin["marketplace"]
    owner = {"name": plugin["author"]["name"]}
    entry = {"name": name, "category": plugin["category"], "description": plugin["description"]}
    return {
        ".claude-plugin/marketplace.json": dump_json(
            {
                "$schema": "https://json.schemastore.org/claude-code-plugin-marketplace.json",
                "name": market["name"],
                "description": market["description"],
                "owner": owner,
                "plugins": [{**entry, "source": f"./plugins/{name}/claude"}],
            }
        ),
        ".agents/plugins/marketplace.json": dump_json(
            {
                "name": market["name"],
                "interface": {"displayName": market["displayName"]},
                "plugins": [
                    {
                        **entry,
                        "category": plugin["category"].capitalize(),
                        "source": {"source": "local", "path": f"./plugins/{name}/codex"},
                        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    }
                ],
            }
        ),
        ".cursor-plugin/marketplace.json": dump_json(
            {
                "name": market["name"],
                "owner": owner,
                "plugins": [{**entry, "source": f"plugins/{name}/cursor"}],
            }
        ),
        ".github/plugin/marketplace.json": dump_json(
            {
                "name": market["name"],
                "description": market["description"],
                "owner": owner,
                "plugins": [{**entry, "source": f"plugins/{name}/copilot"}],
            }
        ),
    }


def build_tree() -> dict[str, bytes]:
    """Every generated file, keyed by its path relative to the repository root."""
    plugin, mcp, _ = load_meta()
    tree: dict[str, bytes] = {}
    for provider in PROVIDERS:
        tree.update(prefixed(f"plugins/{plugin['name']}/{provider}", BUILDERS[provider](plugin, mcp)))
    tree.update(build_marketplaces(plugin))
    return tree


def generate() -> int:
    plugin, _, _ = load_meta()
    tree = build_tree()
    out = ROOT / "plugins" / plugin["name"]
    if out.exists():
        shutil.rmtree(out)
    for rel, data in tree.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Generated {len(tree)} files for {plugin['name']} {plugin['version']}.")
    for provider in PROVIDERS:
        count = sum(1 for rel in tree if rel.startswith(f"plugins/{plugin['name']}/{provider}/"))
        print(f"  {provider:<12} {count:>3} files")
    return 0


def write_zip(out: Path, files: dict[str, bytes]) -> None:
    """A plugin's files as a ZIP whose root is the plugin's root. Fixed dates, so the same sources give the same bytes."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel in sorted(files):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[rel])


def package(providers: tuple[str, ...]) -> int:
    """Write each plugin as a ZIP, the same files as its folder under plugins/."""
    if validate(release=True) != 0:
        print("\nNot packaged: fix the errors above first.")
        return 1
    plugin, mcp, _ = load_meta()
    for provider in providers:
        files = BUILDERS[provider](plugin, mcp)
        out = ROOT / DIST / f"{plugin['name']}-{provider}-{plugin['version']}.zip"
        write_zip(out, files)
        print(f"Wrote {out.relative_to(ROOT)}: {len(files)} files.")
    return 0


# --------------------------------------------------------------------------- validation


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def find_secret_keys(value, path: str, report: Report) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if SECRET_KEY_RE.search(key) and item is not None:
                report.error(f"{path}: key {key!r} looks like a secret. Secrets never go in this repository.")
            if CLIENT_ID_KEY_RE.search(key) and item is not None:
                report.error(f"{path}: key {key!r} holds a client id. The plugins here register themselves, so no client id goes in this repository.")
            find_secret_keys(item, f"{path}.{key}", report)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            find_secret_keys(item, f"{path}[{index}]", report)


def check_meta(plugin: dict, mcp: dict, tools: dict, report: Report) -> None:
    for key in ("name", "displayName", "version", "description", "shortDescription", "author", "keywords", "category"):
        if not plugin.get(key):
            report.error(f"plugin.meta.json: {key} is required")
    if plugin.get("name") and not NAME_RE.match(plugin["name"]):
        report.error("plugin.meta.json: name must be lowercase words joined by hyphens")
    if plugin.get("version") and not SEMVER_RE.match(plugin["version"]):
        report.error("plugin.meta.json: version must look like 1.2.3")
    if plugin.get("repository") and not REPO_RE.match(plugin["repository"]):
        report.error("plugin.meta.json: repository must be owner/name")
    skills_meta = plugin.get("skills", {})
    if not isinstance(skills_meta, dict) or not isinstance(skills_meta.get("userInvocable", True), bool):
        report.error("plugin.meta.json: skills.userInvocable must be true or false")
    for key in ("logo", "composerIcon"):
        asset = plugin.get("interface", {}).get(key)
        if asset and not (ROOT / asset).is_file():
            report.error(f"plugin.meta.json: interface.{key} points to a missing file: {asset}")
    if not (ROOT / "metaplugin" / "PLUGIN_README.md").is_file():
        report.error("metaplugin/PLUGIN_README.md is missing (it becomes README.md in every plugin folder)")
    else:
        readme = (ROOT / "metaplugin" / "PLUGIN_README.md").read_text(encoding="utf-8")
        if "{{INSTALL}}" not in readme:
            report.error("metaplugin/PLUGIN_README.md must contain {{INSTALL}} where the install lines go")
        if "{{CODE}}" not in readme:
            report.error("metaplugin/PLUGIN_README.md must contain {{CODE}} where it says what code the plugin runs")
    if not (ROOT / OPENCODE_SCRIPT).is_file():
        report.error(f"{OPENCODE_SCRIPT} is missing (it becomes index.js in the OpenCode plugin)")
    prompts = plugin.get("interface", {}).get("defaultPrompts", [])
    if len(prompts) > 3:
        report.warn("plugin.meta.json: only the first three defaultPrompts are used")
    # Listing limits of OpenAI's plugin directory, the strictest of the directories.
    for key, limit in (("displayName", LISTING_NAME_MAX), ("shortDescription", LISTING_NAME_MAX), ("description", 4000)):
        if len(str(plugin.get(key) or "")) > limit:
            report.error(f"plugin.meta.json: {key} is longer than {limit} characters, the limit of OpenAI's directory")
    for prompt in prompts[:3]:
        if len(prompt) > LISTING_PROMPT_MAX:
            report.error(f"plugin.meta.json: a defaultPrompt is longer than {LISTING_PROMPT_MAX} characters: {prompt!r}")
    for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        url = plugin.get("interface", {}).get(key)
        if url and not str(url).startswith("https://"):
            report.error(f"plugin.meta.json: interface.{key} must be an https URL")

    if not str(mcp.get("url", "")).startswith("https://"):
        report.error("mcp.meta.json: url must be an https URL")
    if not SERVER_NAME_RE.match(str(mcp.get("serverName", ""))):
        report.error("mcp.meta.json: serverName must be letters and digits, joined by hyphens or underscores")
    hosts = mcp.get("hosts", [])
    if not isinstance(hosts, list) or not all(isinstance(h, str) for h in hosts):
        report.error("mcp.meta.json: hosts must be a list of host names")
        hosts = []
    for host in hosts:
        if not HOST_RE.match(host):
            report.error(f"mcp.meta.json: hosts: {host!r} must be a host name such as api.example.com or *.example.com, with no scheme, port or path")
    if len(hosts) != len(set(hosts)):
        report.error("mcp.meta.json: hosts: duplicate entries")
    server_host = urlsplit(str(mcp.get("url", ""))).hostname or ""
    covered = any(server_host == h or (h.startswith("*.") and server_host.endswith(h[1:])) for h in hosts)
    if hosts and server_host and not covered:
        report.error(f"mcp.meta.json: hosts does not include the MCP server's own host, {server_host}")
    unknown = sorted(set(mcp) - set(MCP_META_KEYS))
    if unknown:
        report.error(
            f"mcp.meta.json: unknown key(s): {', '.join(unknown)}. Every plugin ships the server URL and registers itself; "
            "settings of one client or one directory listing do not go in this repository"
        )
    for key in ("authorizationUrl", "tokenUrl", "registrationUrl"):
        if not str(mcp.get(key, "")).startswith("https://"):
            report.error(f"mcp.meta.json: {key} must be an https URL (OpenAI asks for it in the plugin's MCP file)")
    find_secret_keys(plugin, "plugin.meta.json", report)
    find_secret_keys(mcp, "mcp.meta.json", report)

    names = tools.get("tools", [])
    if len(names) != len(set(names)):
        report.error("tools.json: duplicate tool names")


def check_markdown_links(path: Path, text: str, report: Report) -> None:
    for target in LINK_RE.findall(text):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            continue
        if any(mark in target for mark in ("<", ">", "{")) or target in ("url", "documentUrl"):
            continue  # a placeholder in an example, not a link to a file
        if not (path.parent / target.split("#")[0]).exists():
            report.error(f"{path.relative_to(ROOT)}: link to a missing file: {target}")


def check_tool_names(path: Path, text: str, tools: set[str], mentioned: set[str], report: Report) -> None:
    for word in BACKTICK_RE.findall(text):
        if word in tools:
            mentioned.add(word)
        elif TOOL_PREFIX_RE.match(word) and word not in NOT_TOOLS:
            report.error(f"{path.relative_to(ROOT)}: `{word}` looks like a Loio tool but is not in metaplugin/tools.json")


def check_openai_yaml(path: Path, report: Report) -> None:
    rel = path.relative_to(ROOT)
    if not path.is_file():
        report.error(f"{rel}: missing (Codex reads the skill's display name from it)")
        return
    lines = path.read_text(encoding="utf-8").split("\n")
    if not lines or lines[0] != "interface:":
        report.error(f"{rel}: first line must be 'interface:'")
        return
    found: dict[str, str] = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        match = re.match(r"^  ([a-z_]+): (\".*\")$", line)
        if not match:
            report.error(f"{rel}: expected '  key: \"value\"', got {line!r}")
            continue
        try:
            found[match.group(1)] = json.loads(match.group(2))
        except json.JSONDecodeError:
            report.error(f"{rel}: bad quoted value in {line!r}")
    for key in ("display_name", "short_description"):
        if not found.get(key):
            report.error(f"{rel}: interface.{key} is required")
    if len(found.get("short_description", "")) > 120:
        report.warn(f"{rel}: short_description is longer than 120 characters")


def check_skills(tools: set[str], report: Report) -> set[str]:
    mentioned: set[str] = set()
    skills_dir = ROOT / "skills"
    skill_names = sorted(p.name for p in skills_dir.iterdir() if p.is_dir())
    if not skill_names:
        report.error("skills/: no skills found")
    for name in skill_names:
        folder = skills_dir / name
        skill_md = folder / "SKILL.md"
        if not skill_md.is_file():
            report.error(f"skills/{name}: SKILL.md is missing")
            continue
        text = skill_md.read_text(encoding="utf-8")
        try:
            data, body = parse_frontmatter(text, f"skills/{name}/SKILL.md")
        except ValueError as error:
            report.error(str(error))
            continue
        if data.get("name") != name:
            report.error(f"skills/{name}/SKILL.md: name must equal the folder name")
        for key in INVOCATION_KEYS:
            if key in data:
                report.error(
                    f"skills/{name}/SKILL.md: remove {key!r}. Who may start a skill is set once, as "
                    "skills.userInvocable in metaplugin/plugin.meta.json, and written per client by the generator"
                )
        if not NAME_RE.match(name) or len(name) > 64:
            report.error(f"skills/{name}: name must be lowercase words joined by hyphens, at most 64 characters")
        description = data.get("description", "")
        if not isinstance(description, str) or not description.strip():
            report.error(f"skills/{name}/SKILL.md: description is required")
        elif len(description) > 1024:
            report.error(f"skills/{name}/SKILL.md: description is {len(description)} characters; the limit is 1024")
        elif "<" in description or ">" in description:
            report.error(f"skills/{name}/SKILL.md: description must not contain angle brackets")
        version = data.get("metadata", {}).get("version") if isinstance(data.get("metadata"), dict) else None
        if not isinstance(version, str) or not SEMVER_RE.match(version):
            report.error(f"skills/{name}/SKILL.md: metadata.version must be a quoted version such as \"0.1.0\"")
        if not body.strip():
            report.error(f"skills/{name}/SKILL.md: the body is empty")
        if len(body) > SKILL_BODY_MAX:
            report.warn(
                f"skills/{name}/SKILL.md: the body is {len(body)} characters (over {SKILL_BODY_MAX}); "
                "cut what the tool descriptions already say, or move detail into references/"
            )
        if isinstance(description, str) and len(description) > SKILL_DESCRIPTION_MAX:
            report.warn(
                f"skills/{name}/SKILL.md: description is {len(description)} characters (over "
                f"{SKILL_DESCRIPTION_MAX}); every session loads it, so keep it short"
            )
        check_openai_yaml(folder / "agents" / "openai.yaml", report)

        linked = set()
        for path in sorted(folder.rglob("*.md")):
            content = path.read_text(encoding="utf-8")
            check_markdown_links(path, content, report)
            check_tool_names(path, content, tools, mentioned, report)
            linked.update(t.split("#")[0] for t in LINK_RE.findall(content))
        for ref in sorted((folder / "references").glob("*.md")) if (folder / "references").is_dir() else []:
            if f"references/{ref.name}" not in linked:
                report.warn(f"skills/{name}/references/{ref.name}: not linked from the skill")
        for other in re.findall(r"`(loio-[a-z-]+)`", text):
            if other not in skill_names:
                report.error(f"skills/{name}/SKILL.md: names a skill that does not exist: {other}")
    return mentioned


def check_commands_and_rules(tools: set[str], mentioned: set[str], report: Report) -> None:
    for folder in ("commands", "rules"):
        for path in sorted((ROOT / folder).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            try:
                data, body = parse_frontmatter(text, f"{folder}/{path.name}")
            except ValueError as error:
                report.error(str(error))
                continue
            if not data.get("description"):
                report.error(f"{folder}/{path.name}: frontmatter needs a description")
            if not body.strip():
                report.error(f"{folder}/{path.name}: the body is empty")
            check_tool_names(path, text, tools, mentioned, report)


def check_generated(report: Report) -> None:
    plugin, _, _ = load_meta()
    tree = build_tree()
    for rel, data in tree.items():
        path = ROOT / rel
        if not path.is_file():
            report.error(f"{rel}: generated file is missing. Run: python3 scripts/build.py generate")
        elif path.read_bytes() != data:
            report.error(f"{rel}: out of date. Run: python3 scripts/build.py generate")
    out = ROOT / "plugins" / plugin["name"]
    if out.is_dir():
        for path in sorted(out.rglob("*")):
            rel = path.relative_to(ROOT).as_posix()
            if path.is_file() and path.name not in IGNORED_FILES and rel not in tree:
                report.error(f"{rel}: not produced by the generator. Remove it or run generate.")
    for rel, data in tree.items():
        if rel.endswith(".json"):
            find_secret_keys(json.loads(data), rel, report)


def check_release(plugin: dict, report: Report) -> None:
    if not plugin.get("repository"):
        report.error("release: set repository (owner/name) in metaplugin/plugin.meta.json")
    if not plugin.get("license"):
        report.error("release: set license in metaplugin/plugin.meta.json")
    if not (ROOT / "LICENSE").is_file():
        report.error("release: add a LICENSE file")
    readme = ROOT / "README.md"
    if readme.is_file() and "OWNER/" in readme.read_text(encoding="utf-8"):
        report.error("release: README.md still says OWNER/; put the real GitHub owner in the install commands")
    ui = plugin.get("interface", {})
    for key in ("supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        if not ui.get(key):
            report.warn(f"release: interface.{key} is empty; public plugin directories ask for it")


def validate(release: bool) -> int:
    report = Report()
    try:
        plugin, mcp, tools_meta = load_meta()
    except (OSError, json.JSONDecodeError) as error:
        print(f"ERROR  cannot read metaplugin/: {error}")
        return 1
    tools = set(tools_meta.get("tools", []))
    check_meta(plugin, mcp, tools_meta, report)
    mentioned = check_skills(tools, report)
    check_commands_and_rules(tools, mentioned, report)
    for tool in sorted(tools - mentioned):
        report.warn(f"tool `{tool}` is in metaplugin/tools.json but no skill mentions it")
    if not report.errors:
        check_generated(report)
    if release:
        check_release(plugin, report)

    for message in report.warnings:
        print(f"WARN   {message}")
    for message in report.errors:
        print(f"ERROR  {message}")
    if report.errors:
        print(f"\n{len(report.errors)} error(s), {len(report.warnings)} warning(s).")
        return 1
    print(f"OK: {plugin['name']} {plugin['version']}, {len(report.warnings)} warning(s).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="rebuild plugins/ and the marketplace files from the sources")
    check = sub.add_parser("validate", help="check the sources and that generated files are current")
    check.add_argument("--release", action="store_true", help="also fail on placeholders left to fill before publishing")
    pack = sub.add_parser("package", help=f"write a ZIP of every plugin, or of one, into {DIST}/")
    pack.add_argument("provider", nargs="?", choices=PROVIDERS + ("all",), default="all")
    args = parser.parse_args()
    if args.command == "generate":
        return generate()
    if args.command == "package":
        return package(PROVIDERS if args.provider == "all" else (args.provider,))
    return validate(args.release)


if __name__ == "__main__":
    sys.exit(main())
