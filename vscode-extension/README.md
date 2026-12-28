# Localhost Atlas for VS Code

See everything running on your localhost — ports, processes, Docker
containers and Kubernetes port-forwards — without leaving the editor.

## Requirements

The Localhost Atlas CLI:

```bash
pip install localhost-atlas
```

If `atlas` is not on your PATH, set `localhostAtlas.command` in
settings to its full path.

## Usage

- **Status bar** shows how many ports are listening (and a warning
  count for 24h+ zombie suspects). Click it to open the list.
- **Command Palette → “Localhost Atlas: Show Running Ports”** opens a
  searchable quick pick. Pick a port to copy it, open it in the
  browser, or kill/restart it in a terminal (confirmation happens
  there, same as the CLI).
- **“Localhost Atlas: Refresh Port Count”** re-reads the map.

## Development

No build step and no dependencies — plain JavaScript against the
VS Code API.

```bash
code --extensionDevelopmentPath=$PWD/vscode-extension
```

Packaging for the Marketplace (`vsce package`) is a release-time step;
the extension itself only shells out to `atlas --json`.
