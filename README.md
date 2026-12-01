# Herdr Workbench

A Herdr desktop layout for reviewing agent changes. It keeps the agent and
repository in view, opens changed lines in your existing Neovim, and puts
document previews and pull requests one shortcut away.

## Setup on Omarchy or Apple Silicon macOS

1. Install [Herdr desktop](https://herdr.dev/download/) 0.1.18 or newer and open it.
2. Install Python 3.12+, Git, `curl`, `rg`, Neovim 0.10+, and `gh`. Herdr also
   needs its usual `hc` binary. Sign into `gh` on that machine for Ranch.
   Install Chrome or Chromium for HTML snapshots.
3. Clone this repository, enter it, and run:

   ```sh
   python3 install.py
   ```

   If the official Linux installer and an older distro package are both
   present, select the newer binary:

   ```sh
   python3 install.py --app ~/.local/bin/herdr-app
   ```

The installer checks pinned archives and validates the mods in Herdr before
adding them. It adds the layout alongside `main`, merges shortcuts without
overriding existing bindings, and backs up `keys.json` if it changes it.
`--no-switch` installs without activating Workbench. A rerun accepts
identical mods and refuses divergent local files rather than replacing them.

## Daily use

Open a Git repository in a Herdr space. Hover the Workbench buttons to see
their shortcuts. In the table, **Mod** means **Ctrl** on Linux or **⌘** on
macOS; **Alt** is **Option** on macOS.

| Action | Shortcut | Workflow |
| --- | --- | --- |
| Edit | Mod+Alt+E | Pick a changed or project file and open it in Neovim. |
| Review | Mod+Alt+G | Open Gitview. Pick a changed file, then press `Enter` on a diff line to open it in Neovim. In a diff, select lines and press `a` to write a note; `p` lets you choose an agent and puts the notes in its input for review before sending. |
| Preview | Mod+Alt+O | Pick a Markdown or HTML file. Click **Preview**, or press Ctrl+Shift+V while the file editor is focused. HTML renders as a snapshot; **Open in Browser** uses the saved page. |
| PRs | Mod+Alt+R | See the current repo's pull requests, reviews, and checks in Herdr Ranch. |
| Help | **?** button | Open Herdr's live keybinding reference. |

Return to the stock layout with **Switch Layout** in Herdr's command palette.
Use Herdr's **Zoom Pane** action when a diff or preview needs more space.
[gh-dash](https://gh-dash.dev/) is an alternative for a PR queue across
multiple repositories.

## What travels with the clone

The layout, toolbar, key preferences, and [dependency pins](sources.json).
Each machine keeps its own Neovim config, Herdr spaces and terminal history,
review notes, GitHub login, and generated mod files. No personal ticket
board, Slack connector, or Jira credentials are configured.

The pinned dependencies are `herdr-nvim`, `herdr-gitview`, the PR mod from
Herdr Ranch, and the File Editor, terminal file links, and Go to File mods
from Power Tools. `herdr-nvim` and Gitview run local tools and read the
active project; Ranch queries GitHub using `gh` and fetches GitHub avatars.
Power Tools' HTML preview runs Chromium and a loopback helper.

## Validation

Run `python3 -m unittest discover -s tests`. `install.py` also calls
`herdr-app check` on each mod. For a manual smoke test, open a temporary
checkout, inspect an unstaged change, jump to its line in Neovim, then open a
Markdown file, an HTML file, and the repo's PR list.
