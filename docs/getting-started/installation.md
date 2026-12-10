# Installation

Open Incursion `0.1.0` requires **Python 3.10 or newer** and uses only the Python standard library at runtime (`dependencies = []` in `pyproject.toml`). Development and testing require `pytest >= 7.0`.

## Prerequisites

- Python `>= 3.10`
- `pip` (with editable install support)
- Git (for cloning the repository)

Verify your Python version:

```bash
python --version
```

## Install from Source (Editable)

Clone the repository and install Open Incursion in editable mode with development dependencies:

```bash
git clone https://github.com/open-incursion/open-incursion.git
cd open-incursion
python -m pip install -e ".[dev]"
```

For a runtime-only editable install without `pytest`:

```bash
python -m pip install -e .
```

## Verify Installation

Confirm the package metadata and CLI entrypoint:

```bash
python -m pip show open-incursion
open-incursion --version
```

Expected output from `open-incursion --version`:

```text
Open Incursion 0.1.0
```

You can also verify the test suite passes:

```bash
python -m pytest
```

## Next Steps

- [Quickstart](quickstart.md) — Start the Platform UI and call the REST API.
- [First Project](first-project.md) — Run a planning workflow and independent review.
