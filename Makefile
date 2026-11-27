VENV := .venv
HOST_PYTHON ?= python
VENV_STAMP := $(VENV)/.requirements-installed

ifeq ($(OS),Windows_NT)
	VENV_PYTHON := $(VENV)/Scripts/python.exe
	STREAMLIT := $(VENV)/Scripts/streamlit.exe
else
	VENV_PYTHON := $(VENV)/bin/python
	STREAMLIT := $(VENV)/bin/streamlit
endif

.PHONY: setup run clean

setup: $(VENV_STAMP)

$(VENV_STAMP): requirements.txt
	$(HOST_PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install -r requirements.txt
	$(HOST_PYTHON) -c "from pathlib import Path; Path('$(VENV_STAMP)').touch()"

run: $(VENV_STAMP)
	$(STREAMLIT) run streamlit_chatbot.py

clean:
	$(HOST_PYTHON) -c "import shutil; shutil.rmtree('$(VENV)', ignore_errors=True)"
