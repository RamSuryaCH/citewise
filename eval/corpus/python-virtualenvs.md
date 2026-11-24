# Python virtual environments

A virtual environment is a directory that contains its own Python interpreter link and its own `site-packages`. It keeps one project's dependencies separate from another's and from the system Python.

Create one with `python -m venv .venv` and activate it with `source .venv/bin/activate` on macOS or Linux. After activation, `pip install` puts packages inside `.venv` only. Deactivate with `deactivate`.

Never commit the `.venv` directory to Git: it is large, platform-specific and can be recreated. Commit a dependency list instead, such as `pyproject.toml` or `requirements.txt`, and pin versions with a lock file when you need reproducible installs.

Tools such as `uv` and `pipx` build on the same idea. `uv` is a fast installer and resolver that can create environments and install from a lock file. `pipx` installs command-line applications each into its own isolated environment so their dependencies cannot clash.
