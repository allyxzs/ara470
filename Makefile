.PHONY: test demo serve grafico check assets

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	./bin/ara470 demo

serve:
	./bin/ara470 serve

grafico:
	./bin/ara470 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara470 grafico /tmp/ara470-grafico.svg
	diff assets/grafico.svg /tmp/ara470-grafico.svg
