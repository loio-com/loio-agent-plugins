# Assets

Brand files that the generator copies into the plugins.

| File | Used as |
|---|---|
| `logo.png` | Plugin logo, listing icon, and the small icon next to the plugin's name. Square PNG, 512 x 512 or larger. |

To change it, replace the file, keep the name, and run `python3 scripts/build.py generate`. Claude's directory takes a plugin's listing icon only once, the first time the plugin is submitted, so a later change does not reach that listing.

`interface.logo` and `interface.composerIcon` in `metaplugin/plugin.meta.json` name the files to use. Both point to `logo.png`; to give the small icon its own file, add it here and point `composerIcon` to it.

This README is not copied into the plugins.
