"""Mirrors of backend-ot's edge API (contracts/openapi/backend-ot.openapi.json), and the box's own models.

The mirrors ignore fields they don't know: a box in the field must keep working when backend-ot adds
a field. tests/test_backend_ot_contract.py checks every field they read against the contract, so a
rename or removal fails here first.
"""
