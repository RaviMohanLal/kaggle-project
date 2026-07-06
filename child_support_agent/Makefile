.PHONY: install playground run stop-server generate-traces grade

install:
	agents-cli install

playground:
	uv run agents-cli playground

run:
	uv run agents-cli run "Sam is upset by a siren. What calming strategy should I use?"

stop-server:
	uv run agents-cli run --stop-server

generate-traces:
	uv run python tests/eval/generate_traces.py

grade:
	uv run agents-cli eval grade
