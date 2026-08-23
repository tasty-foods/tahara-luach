YEAR ?= 5787
PORT ?= 8000

.PHONY: all calendar poster verify serve static clean
all: calendar poster

calendar:
	python3 build.py $(YEAR)

poster: calendar
	python3 tile.py $(YEAR)

verify:
	python3 verify.py

serve:
	uvicorn app:app --reload --port $(PORT)

static:
	python3 export_static.py

clean:
	rm -rf out cache dist
