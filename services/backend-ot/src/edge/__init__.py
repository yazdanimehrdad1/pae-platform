"""The edge module: what a paired edge collector reads (its poll plan) and how its readings come in.

Separate from the cloud poller and from sites/devices: the box authenticates with its own token, reads
only what the poll plan lists, and its readings enter through acquisition.store_readings like any
other source.
"""
