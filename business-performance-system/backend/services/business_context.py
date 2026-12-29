from typing import Any, Dict, List, Optional


class BusinessContext:
    """Tracks conversational state strictly scoped to a single uploaded dataset."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        self.data: Dict[str, Any] = data if data is not None else {}

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def update(
        self,
        intent: str,
        metric: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_name: Optional[str] = None,
        ranked_entities: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self.data["last_intent"] = intent
        if metric:
            self.data["last_metric"] = metric
        if entity_type:
            self.data["last_entity_type"] = entity_type
        if entity_name:
            self.data["last_entity_name"] = entity_name
        if ranked_entities is not None:
            self.data["last_ranked_entities"] = ranked_entities

    @property
    def last_intent(self) -> Optional[str]:
        return self.data.get("last_intent")

    @property
    def last_metric(self) -> Optional[str]:
        return self.data.get("last_metric")

    @property
    def last_entity_type(self) -> Optional[str]:
        return self.data.get("last_entity_type")

    @property
    def last_entity_name(self) -> Optional[str]:
        return self.data.get("last_entity_name")

    @property
    def last_ranked_entities(self) -> List[Dict[str, Any]]:
        return self.data.get("last_ranked_entities", [])
