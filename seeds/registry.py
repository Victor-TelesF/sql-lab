from . import benchmark, commerce, finance, infra, logistics, ocean, telemetry, weather

# Dependency order: append domains here; never infer order from filesystem entries.
DOMAINS = {
    "commerce": commerce,
    "telemetry": telemetry,
    "finance": finance,
    "weather": weather,
    "ocean": ocean,
    "logistics": logistics,
    "infra": infra,
    "benchmark": benchmark,
}
