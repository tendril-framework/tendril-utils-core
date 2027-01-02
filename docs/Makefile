SPHINXBUILD ?= sphinx-build
SPHINXOPTS ?= -W
BUILDDIR ?= ../_build

help:
	$(SPHINXBUILD) -M help . $(BUILDDIR) $(SPHINXOPTS)

.PHONY: help Makefile
%: Makefile
	$(SPHINXBUILD) -M $@ . $(BUILDDIR) $(SPHINXOPTS)
