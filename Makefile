all: install run

install:
	uv sync

run:
	uv run python3 -m src

clean:
	rm -rf __pycache__ src/__pycache__ .venv