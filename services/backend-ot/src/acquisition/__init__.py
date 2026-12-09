"""Data acquisition: the one place readings enter the historian.

Every way a site's data arrives (the cloud poller today, an edge collector later) ends in
store_readings. Everything that reads stored readings is the same for every site.
"""
