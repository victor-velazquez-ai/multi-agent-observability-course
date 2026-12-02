def select_environment(records: list[dict], agent_id: str, environment: str) -> list[dict]:
    return [
        item
        for item in records
        if item.get("agent_id") == agent_id and item.get("environment") == environment
    ]
