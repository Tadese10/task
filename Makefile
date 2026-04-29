.PHONY: run download-overture load match summarize test

run: load match summarize

download-overture:
	uv run python -m infobelpro_mons.download_overture

load:
	uv run python -m infobelpro_mons.cli load

match:
	uv run python -m infobelpro_mons.cli match

summarize:
	uv run python -m infobelpro_mons.cli summarize

test:
	uv run --extra dev pytest
