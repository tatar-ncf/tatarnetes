# The Tatarnetes repository of the Cozystack catalog.
#
#   make gen     application definitions from the charts' schemas and logos
#   make check   schemas, references and mutations; needs helm and cozypkg
#   make stage   the tree that publish.yml publishes, in _out/

.PHONY: gen check stage

gen:
	python3 tools/gen-appdefs.py

check:
	python3 tools/check.py

stage:
	tools/stage.sh _out
