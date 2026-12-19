"""The default sites as the data migrations insert them (migrations/0003_default_sites.sql, and
their shipped configs in 0008_default_site_configs.sql).

The database is the only store for sites; this module only reads the migration file, so code that
has no database (the in-memory repository for tests, the Postman example) starts from exactly the
sites a freshly migrated Postgres has (with the Modbus slots 0007 writes in, and 0009's rename of
"collectors" to "nodes"). Runtime with Postgres never uses it.
"""

import json
import re
from functools import cache
from pathlib import Path

from powerflow.errors import SiteConfigError
from powerflow.site_config import SiteConfig, with_modbus_slots

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
SEED_MIGRATION = MIGRATIONS_DIR / "0003_default_sites.sql"
DEFAULT_CONFIGS_MIGRATION = MIGRATIONS_DIR / "0008_default_site_configs.sql"
_SITE = re.compile(
    r"INSERT INTO sites \(name, config\) VALUES \('([^']+)', \$site\$(.*?)\$site\$", re.S
)
_DEFAULT_CONFIG = re.compile(
    r"INSERT INTO default_site_configs \(name, config\) VALUES \('([^']+)', \$site\$(.*?)\$site\$",
    re.S,
)
_ACTIVE = re.compile(r"'active_site', '\{\"site\": \"([^\"]+)\"\}'")
_OLD_NODES_KEY = "collectors"
_OLD_NODE_KEY = "collector"
_ASSETS_PLACED_ON_A_NODE = ("bess", "pv")


def _config_with_nodes(document: str) -> SiteConfig:
    """Validate a 0003/0008 document after 0009's rename: `collectors` → `nodes`, and each BESS
    and PV's `collector` → `node`."""
    config = json.loads(document)
    if _OLD_NODES_KEY in config:
        config["nodes"] = config.pop(_OLD_NODES_KEY)
    for kind in _ASSETS_PLACED_ON_A_NODE:
        for element in config.get(kind, []):
            if _OLD_NODE_KEY in element:
                element["node"] = element.pop(_OLD_NODE_KEY)
    return SiteConfig.model_validate(config)


@cache
def _migration_text() -> str:
    return SEED_MIGRATION.read_text(encoding="utf-8")


def default_sites() -> dict[str, SiteConfig]:
    """name → config of every site the migration inserts, as migrated (slots written in)."""
    sites = {
        name: with_modbus_slots(_config_with_nodes(document))
        for name, document in _SITE.findall(_migration_text())
    }
    if not sites:
        raise SiteConfigError(f"{SEED_MIGRATION.name} inserts no sites")
    return sites


def default_site_configs() -> dict[str, SiteConfig]:
    """name → the shipped config a default site resets to, as 0008 stores it (renamed by 0009)."""
    text = DEFAULT_CONFIGS_MIGRATION.read_text(encoding="utf-8")
    configs = {
        name: _config_with_nodes(document) for name, document in _DEFAULT_CONFIG.findall(text)
    }
    if not configs:
        raise SiteConfigError(f"{DEFAULT_CONFIGS_MIGRATION.name} stores no default configs")
    return configs


def default_active_site() -> str:
    match = _ACTIVE.search(_migration_text())
    if match is None:
        raise SiteConfigError(f"{SEED_MIGRATION.name} sets no active site")
    return match.group(1)
