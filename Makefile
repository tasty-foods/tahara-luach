YEAR ?= 5787
PORT ?= 8000

.PHONY: all calendar poster verify serve clean
all: calendar poster

calendar:
	python3 build.py $(YEAR)

poster: calendar
	python3 tile.py $(YEAR)

verify:
	python3 verify.py

serve:
	uvicorn app:app --reload --port $(PORT)

clean:
	rm -rf out cache
