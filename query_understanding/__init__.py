"""Lightweight query understanding.

Rule-based parsing of query intent + constraints (no LLM required for simple
queries). An optional LLM provider may be injected for complex natural-language
queries; when absent, everything degrades to deterministic rules.
"""
