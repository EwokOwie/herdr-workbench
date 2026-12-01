import { View, div } from "gpui-kit";
import { Button, h_flex } from "gpui-base";
import { keys, run, spaces, theme } from "herdr";

const actions = [
  ["edit", "Edit", "Find an agent-touched file and open it in Neovim", "herdr-nvim.pick"],
  ["review", "Review", "Review the working tree or compare with the base branch", "mod.open:gitview-sidebar"],
  ["preview", "Preview", "Find a document to preview; use Preview in the editor to render it", "mod.open:go-to-file"],
  ["prs", "PRs", "Show pull requests and checks for this repository", "mod.open:herdr-ranch-prs"],
  ["help", "?", "Show Herdr keyboard shortcuts", "app.help"],
];

const modifiers = { ctrl: "Ctrl", cmd: "⌘", alt: "Alt", shift: "Shift" };

function shortcut(action, bindings) {
  const binding = bindings.find((key) => key.action === action && key.section === "layout:workbench")
    ?? bindings.find((key) => key.action === action && key.section === "global");
  return binding?.keys.replace(/ctrl-shift-\?$/, "ctrl-shift-/").split("-")
    .map((part) => modifiers[part] ?? part.toUpperCase()).join("+");
}

export default class WorkbenchActions extends View {
  render() {
    const t = theme();
    const bindings = keys();
    const space = spaces().find((space) => space.active);
    return h_flex().id("workbench-toolbar").size_full().min_w(0).px(10).gap(4)
      .items_center().bg(t.chrome).border_b(1).border_color(t.border)
      .child(div().flex_1().min_w(0).text_size(11.5).text_color(t.muted).truncate()
        .child(space?.branch ? `Workbench  /  ${space.branch}` : "Workbench"))
      .children(actions.map(([id, label, hint, action]) => {
        const key = shortcut(action, bindings);
        return Button.new(`workbench-${id}`).child(label).h(26).px(9).flex_none()
          .text_size(12).rounded(6).text_color(t.foreground).bg(t.surface)
          .hover((s) => s.bg(t.raised))
          .accessibility_label(hint).tooltip(key ? `${hint} · ${key}` : hint)
          .on_click(() => run(action));
      }));
  }
}
