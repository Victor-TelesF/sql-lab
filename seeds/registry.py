from . import commerce, telemetry

# Dependency order: append domains here; never infer order from filesystem entries.
DOMAINS = {"commerce": commerce.TABLES, "telemetry": telemetry.TABLES}
