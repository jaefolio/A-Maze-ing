.PHONY: install run debug clean fclean lint lint-strict build

install: .venv/bin/python
	.venv/bin/python -m pip install "pydantic>=2,<3" flake8 mypy
	.venv/bin/python -m pip install mlx-2.2-py3-none-any.whl

.venv/bin/python:
	python3 -m venv .venv

.test/bin/python:
	python3 -m venv .test

run: .venv/bin/python
	.venv/bin/python a_maze_ing.py config.txt

debug: .venv/bin/python
	.venv/bin/python -m pdb a_maze_ing.py config.txt

clean:
	rm -rf __pycache__  .mypy_cache mazegen/__pycache__ mazegen/.mypy_cache app/__pycache__ .test dist/ 


fclean: clean
	rm -rf .venv

lint: .venv/bin/python
	.venv/bin/python -m flake8 . --extend-exclude=.venv,venv
	.venv/bin/python -m mypy . --exclude '(^|/)\.?venv/' \
		--warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict: .venv/bin/python
	.venv/bin/python -m flake8 . --extend-exclude=.venv,venv
	.venv/bin/python -m mypy . --exclude '(^|/)\.?venv/' --strict

build: .test/bin/python
	.test/bin/python -m pip install --upgrade pip build
	.test/bin/python -m pip install "pydantic>=2,<3"
	.test/bin/python -m pip install mlx-2.2-py3-none-any.whl
	.test/bin/python -m build --wheel --outdir dist
	.test/bin/python -m pip install --force-reinstall dist/*.whl
	rm -rf build/ *.egg-info