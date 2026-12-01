#!/usr/bin/env python3
"""Install the Workbench layout and its pinned Herdr desktop mods."""

import argparse
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MINIMUM_VERSION = (0, 1, 18)


def load(path):
    return json.loads(path.read_text())


def json_text(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def platform_target():
    system = platform.system()
    arch = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x86_64"}.get(platform.machine())
    if system == "Darwin" and arch == "aarch64":
        return "macos", "aarch64-apple-darwin"
    if system == "Linux" and arch:
        return "linux", f"{arch}-unknown-linux-gnu"
    raise ValueError("Workbench supports Linux x86_64/arm64 and Apple Silicon macOS.")


def download_sources(stage, target):
    for name, source in load(ROOT / "sources.json").items():
        root = source["archive"].format(target=target)
        if "url" in source:
            url, expected = source["url"], source["sha256"]
        else:
            url, expected = f"{source['base']}{root}.tar.gz", source["sha256"][target]
        archive = stage / f"{name}.tar.gz"
        subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", archive, url], check=True)
        if digest(archive) != expected:
            raise ValueError(f"Checksum mismatch for {name}; no configuration was installed.")
        with tarfile.open(archive) as bundle:
            bundle.extractall(stage, filter="data")
        yield name, stage / root


def merge_bindings(current, additions):
    merged = {section: dict(bindings) for section, bindings in current.items()}
    for section, bindings in additions.items():
        for key, action in bindings.items():
            if key in merged.setdefault(section, {}) and merged[section][key] != action:
                raise ValueError(f"Shortcut {key} in {section} already has an action.")
            merged[section][key] = action
    for key, action in additions["layout:workbench"].items():
        for section in ("global", "terminal"):
            existing = current.get(section, {}).get(key)
            if existing is not None and existing != action:
                raise ValueError(f"Shortcut {key} already has an action in {section}.")
    return merged


def key_additions(sources, system):
    powers = sources["powertools"] / "packages"
    additions = {"layout:workbench": load(ROOT / "keys.json")[system]}
    for package in ("file-editor", "go-to-file"):
        sections = load(powers / package / "keys.json")
        additions.update((section, bindings) for section, bindings in sections.items() if section != "global")
    modifier = "cmd" if system == "macos" else "ctrl"
    additions["mod:herdr-ranch-prs"] = {
        f"{modifier}-r": "herdr-ranch-prs.refresh",
        f"{modifier}-o": "herdr-ranch-prs.browser",
    }
    return additions


def stage_mods(sources, mods, home, app, hc):
    powers = sources["powertools"] / "packages"
    upstream = [
        sources["nvim"] / "herdr-app/mods",
        sources["gitview"] / "herdr-app/mods",
        sources["ranch"] / "herdr-ranch-prs/mods",
        powers / "file-editor/mods",
        powers / "go-to-file/mods",
        ROOT / "mods",
    ]
    ignored = shutil.ignore_patterns("*.test.mjs", "gpui-kit.d.ts", "jsconfig.json")
    for directory in upstream:
        for mod in directory.iterdir():
            shutil.copytree(mod, mods / mod.name, ignore=ignored)

    gitview_bin = mods / "gitview/bin/herdr-gitview"
    gitview_bin.parent.mkdir()
    shutil.copy2(sources["gitview"] / "bin/herdr-gitview", gitview_bin)
    (mods / "gitview/config.json").write_text(json_text({
        "bin": str(home / "mods/gitview/bin/herdr-gitview"),
        "herdr_app": str(app),
        "hc": str(hc),
    }))

    # The pinned Neovim release expects a wrapper and a Lua runtime alongside its binary.
    nvim = mods / "herdr-nvim"
    runtime = nvim / "runtime"
    (runtime / "bin").mkdir(parents=True)
    for directory in ("lua", "plugin"):
        shutil.copytree(sources["nvim"] / directory, runtime / directory)
    shutil.copy2(sources["nvim"] / "bin/herdr-nvim", runtime / "bin/herdr-nvim")
    shutil.copy2(sources["nvim"] / "herdr-app/install-nvim.sh", runtime / "bin/install-nvim.sh")
    final_mod = home / "mods/herdr-nvim"
    wrapper = nvim / "bin/herdr-nvim"
    wrapper.parent.mkdir()
    environment = {
        "HERDR_NVIM_HOST": "app",
        "HERDR_NVIM_SELF": str(final_mod / "bin/herdr-nvim"),
        "HERDR_NVIM_PLUGIN_ROOT": str(final_mod / "runtime"),
        "HERDR_APP_HOME": str(home),
        "HERDR_APP_BIN": str(app),
    }
    lines = [f"export {key}={shlex.quote(value)}" for key, value in environment.items()]
    lines.append(f'exec {shlex.quote(str(final_mod / "runtime/bin/herdr-nvim"))} "$@"')
    wrapper.write_text("#!/bin/sh\n" + "\n".join(lines) + "\n")
    wrapper.chmod(0o755)


def same_mod(source, target):
    return target.is_dir() and not target.is_symlink() and all(
        (target / path.relative_to(source)).is_file()
        and not (target / path.relative_to(source)).is_symlink()
        and digest(path) == digest(target / path.relative_to(source))
        for path in source.rglob("*") if path.is_file()
    )


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".workbench-", delete=False) as stream:
        name = stream.name
        try:
            stream.write(data)
            stream.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def install(home, app, hc, switch):
    system, target = platform_target()
    version = subprocess.check_output([app, "--version"], text=True).strip()
    match = re.fullmatch(r"herdr-app (\d+)\.(\d+)\.(\d+)", version)
    if not match or tuple(map(int, match.groups())) < MINIMUM_VERSION:
        raise ValueError(f"Herdr desktop 0.1.18 or later is required; found {version}.")
    env = {**os.environ, "HERDR_APP_HOME": str(home)}
    subprocess.run([app, "status"], env=env, check=True, stdout=subprocess.DEVNULL)
    keys_path = home / "keys.json"
    original = keys_path.read_bytes()
    layouts = {
        home / "layouts" / name: (ROOT / name).read_bytes()
        for name in ("workbench.json", "workbench.svg")
    }
    for path, data in layouts.items():
        if path.is_symlink() or (path.exists() and path.read_bytes() != data):
            raise ValueError(f"Found a different user-owned file at {path}.")

    with tempfile.TemporaryDirectory(prefix=".workbench-", dir=home) as directory:
        stage = Path(directory)
        sources = dict(download_sources(stage, target))
        merged = merge_bindings(json.loads(original), key_additions(sources, system))
        mods = stage / "mods"
        mods.mkdir()
        stage_mods(sources, mods, home, app, hc)
        pending = {}
        for mod in sorted(mods.iterdir()):
            path = home / "mods" / mod.name
            if path.exists() or path.is_symlink():
                if not same_mod(mod, path):
                    raise ValueError(f"Found a different user-owned mod at {path}.")
            else:
                pending[mod] = path
            subprocess.run([app, "check", mod], env=env, check=True)

        if keys_path.read_bytes() != original:
            raise ValueError("Herdr's shortcuts changed during setup; run the installer again.")
        if merged != json.loads(original):
            with tempfile.NamedTemporaryFile(prefix="keys.json.before-workbench-", dir=home, delete=False) as backup:
                backup.write(original)
            atomic_write(keys_path, json_text(merged).encode())
        for source, path in pending.items():
            source.rename(path)
        for path, data in layouts.items():
            if not path.exists():
                atomic_write(path, data)
    if switch:
        subprocess.run([app, "do", "layout.switch", '{"name":"workbench"}'], env=env, check=True)
    print(f"Workbench installed in {home} ({version}).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default=os.getenv("HERDR_APP_BIN") or shutil.which("herdr-app"))
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("HERDR_APP_HOME", Path.home() / ".config/herdr-app")))
    parser.add_argument("--no-switch", action="store_true", help="Install without switching the open layout.")
    args = parser.parse_args()
    hc = shutil.which("hc")
    missing = [name for name in ("curl", "git", "nvim", "rg", "gh") if not shutil.which(name)]
    if missing or not args.app or not hc:
        parser.error("Required executable(s) missing: " + ", ".join(
            missing + ([] if args.app else ["herdr-app"]) + ([] if hc else ["hc"])
        ))
    try:
        install(args.home.resolve(), Path(args.app).absolute(), Path(hc).absolute(), not args.no_switch)
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Workbench: {error}\n")


if __name__ == "__main__":
    main()
