.PHONY: data scan test clean demo

data:
	python3 scripts/fetch_data.py --out data/raw

scan:
	PYTHONPATH=src python3 -m catalog_doctor report --data data/raw --out reports

test:
	python3 -m pytest

clean:
	rm -rf reports/*.md reports/*.json reports/*.html reports/evidence/*.csv

demo: data
	PYTHONPATH=src python3 -m catalog_doctor report --data data/raw --out reports
	@echo "open reports/catalog_report.html"
