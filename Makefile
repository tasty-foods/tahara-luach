YEAR ?= 5787

.PHONY: all calendar poster clean
all: calendar poster

calendar:
	python3 build.py $(YEAR)

poster: calendar
	python3 tile.py $(YEAR)

clean:
	rm -rf out
