# Herdr Workbench

- Keep the layout, shortcuts and installer portable across Linux and Apple Silicon macOS.
- Pin dependency archives and verify checksums before extracting them. Read the installed Herdr app guide before changing the live configuration.
- Keep machine state, secrets, work data and downloaded dependencies out of Git.
- Use an isolated Herdr app home and core for integration testing. Never exercise Git write actions against a user's checkout in a smoke test.
- Validate with `python3 -m unittest discover -s tests` and `herdr-app check` for changed mods.
