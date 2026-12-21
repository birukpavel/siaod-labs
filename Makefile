VARIANT := 2
PYTHON  := python3

# Репозиторий курса (в нём scripts/generate_data.py)
FOS ?= ../data-structures-and-algorithms
SET ?= arrays

.PHONY: help data lab01 lab02 lab03 lab04 lab05 lab06 lab07 lab08 lint

help:
	@echo "Вариант $(VARIANT), seed $$(( 30 + $(VARIANT) ))"
	@echo "  make data FOS=<путь> [SET=arrays|ops]  — данные варианта"
	@echo "  make lab01                             — ЛР 1"
	@echo "  make lab02                             — ЛР 2"
	@echo "  make lab03                             — ЛР 3"
	@echo "  make lab04                             — ЛР 4"
	@echo "  make lab05                             — ЛР 5"
	@echo "  make lab06                             — ЛР 6"
	@echo "  make lab07                             — ЛР 7"
	@echo "  make lab08                             — ЛР 8"
	@echo "  make lint                              — black и pylint"

data:
	$(PYTHON) $(FOS)/scripts/generate_data.py \
		--variant $(VARIANT) --only $(SET) --out data/generated

lab01:
	$(PYTHON) lab01/lab01_complexity.py --variant $(VARIANT) --out lab01/figures

lab02:
	$(PYTHON) lab02/lab02_recursion_structures.py --variant $(VARIANT) --out lab02/figures

lab03:
	$(PYTHON) lab03/lab03_sorts.py --variant $(VARIANT) --out lab03/figures

lab04:
	$(PYTHON) -m lab04.lab04_sorts --variant $(VARIANT) --out lab04/figures

lab05:
	$(PYTHON) -m lab05.lab05_bst --variant $(VARIANT)

lab06:
	$(PYTHON) -m lab06.lab06_search --variant $(VARIANT) --out lab06/figures

lab07:
	$(PYTHON) -m lab07.lab07_substring_search --variant $(VARIANT) --out lab07/figures

lab08:
	PYTHONHASHSEED=$$((30 + $(VARIANT))) $(PYTHON) -m lab08.lab08_hash_table --variant $(VARIANT) --out lab08/figures

lint:
	$(PYTHON) -m black --check .
	PYTHONPATH=. $(PYTHON) -m pylint lab_support.py $(wildcard lab*/*.py)
