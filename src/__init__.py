"""Regression Test Suite Optimizer.

Selects regression tests to reduce testing time while preserving coverage of
changed functions. Two problem variants are supported:

* Min-cost cover (weighted set cover): cover every coverable changed function
  at minimum total runtime. See ``greedy.py`` and ``exact.py``.
* Budgeted max coverage: under a fixed time budget, cover as many changed
  functions as possible. See ``budgeted.py`` and ``exact.py``.
"""
