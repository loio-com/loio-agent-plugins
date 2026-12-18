// The Loio plugin for OpenCode. Other clients read a plugin's parts from manifest files;
// OpenCode asks a plugin to register them. This script registers what manifest.json lists:
// the Loio MCP server, the skills in skills/ and the commands in commands/. It does nothing
// else: no network calls, no writes, no hooks.
//
// Source: metaplugin/opencode/index.js. scripts/build.py copies it into the plugin folder
// and writes manifest.json beside it.

import { readFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin } from "@opencode/plugin"

const root = dirname(fileURLToPath(import.meta.url))

function read(...parts) {
  return readFileSync(join(root, ...parts), "utf8").replace(/\r\n/g, "\n")
}

// The Markdown after a file's frontmatter block.
function body(text) {
  if (!text.startsWith("---\n")) return text
  const end = text.indexOf("\n---\n", 4)
  return end === -1 ? text : text.slice(end + 5).replace(/^\n+/, "")
}

const manifest = JSON.parse(read("manifest.json"))

export default Plugin.define({
  id: manifest.id,
  async setup(ctx) {
    const skills = manifest.skills.map((skill) => ({
      id: skill.id,
      name: skill.id,
      description: skill.description,
      path: join(root, "skills", skill.id, "SKILL.md"),
      content: body(read("skills", skill.id, "SKILL.md")),
    }))
    const commands = manifest.commands.map((command) => ({
      name: command.name,
      description: command.description,
      template: body(read(command.file)).trim(),
    }))

    // A server or a skill the user already has under the same name stays as they set it.
    await ctx.mcp.transform((editor) => {
      if (!editor.get(manifest.server.name)) {
        editor.set(manifest.server.name, { type: "remote", url: manifest.server.url })
      }
    })
    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        if (!editor.get(skill.id)) editor.add(skill)
      }
    })
    await ctx.command.transform((editor) => {
      for (const command of commands) {
        editor.add({
          name: command.name,
          description: command.description,
          // The command's text, then whatever the user typed after the command.
          execute: async ({ sessionID, prompt, delivery }) => {
            const typed = (prompt.text ?? "").trim()
            const text = typed ? `${command.template}\n\n${typed}` : command.template
            await ctx.session.prompt({ ...prompt, sessionID, text, delivery })
          },
        })
      }
    })
  },
})
