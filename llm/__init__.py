"""Configurable LLM provider layer.

A thin, swappable LLM interface with structured-output support. Concrete
providers read credentials from the environment (never hardcoded) and degrade
gracefully when unavailable.
"""
