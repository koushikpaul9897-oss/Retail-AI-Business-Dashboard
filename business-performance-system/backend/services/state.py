import uuid
from dataclasses import dataclass, field
from datetime import datetime
from threading import RLock
from typing import Any, Dict, List, Optional

import pandas as pd


@dataclass
class DatasetStore:
    """Thread-safe container for the active dataset and its chat context.

    Keeping all state behind this interface makes swapping in MongoDB or Redis
    straightforward without changing route or analytics logic.
    """

    dataset_id: Optional[str] = None
    filename: Optional[str] = None
    stored_path: Optional[str] = None
    uploaded_at: Optional[str] = None
    raw_df: Optional[pd.DataFrame] = None
    cleaned_df: Optional[pd.DataFrame] = None
    mapping: Dict[str, Optional[str]] = field(default_factory=dict)
    mapping_confidence: Dict[str, float] = field(default_factory=dict)
    validation_report: Dict[str, Any] = field(default_factory=dict)
    chat_history: List[Dict[str, Any]] = field(default_factory=list)
    chat_context: Dict[str, Any] = field(default_factory=dict)
    currency_symbol: str = "₹"
    _lock: RLock = field(default_factory=RLock, repr=False)

    def has_dataset(self) -> bool:
        with self._lock:
            return self.cleaned_df is not None and not self.cleaned_df.empty

    def set_dataset(
        self,
        filename: str,
        stored_path: str,
        raw_df: pd.DataFrame,
        cleaned_df: pd.DataFrame,
        mapping: Dict[str, Optional[str]],
        mapping_confidence: Dict[str, float],
        validation_report: Dict[str, Any],
    ) -> str:
        with self._lock:
            self.dataset_id = str(uuid.uuid4())
            self.filename = filename
            self.stored_path = stored_path
            self.uploaded_at = datetime.now().isoformat(timespec="seconds")
            self.raw_df = raw_df
            self.cleaned_df = cleaned_df
            self.mapping = mapping
            self.mapping_confidence = mapping_confidence
            self.validation_report = validation_report
            # Strictly reset chatbot history and context on every dataset replacement
            self.chat_history = []
            self.chat_context = {"dataset_id": self.dataset_id}
            return self.dataset_id

    def update_mapping(
        self,
        cleaned_df: pd.DataFrame,
        mapping: Dict[str, Optional[str]],
        mapping_confidence: Dict[str, float],
        validation_report: Dict[str, Any],
    ) -> None:
        with self._lock:
            self.cleaned_df = cleaned_df
            self.mapping = mapping
            self.mapping_confidence = mapping_confidence
            self.validation_report = validation_report
            self.chat_history = []
            self.chat_context = {"dataset_id": self.dataset_id}

    def clear(self) -> Optional[str]:
        with self._lock:
            old_path = self.stored_path
            self.dataset_id = None
            self.filename = None
            self.stored_path = None
            self.uploaded_at = None
            self.raw_df = None
            self.cleaned_df = None
            self.mapping = {}
            self.mapping_confidence = {}
            self.validation_report = {}
            self.chat_history = []
            self.chat_context = {}
            return old_path

    def reset_chat(self) -> None:
        with self._lock:
            self.chat_history = []
            self.chat_context = {"dataset_id": self.dataset_id} if self.dataset_id else {}

    def get_metadata(self) -> Dict[str, Any]:
        with self._lock:
            if not self.has_dataset():
                return {"loaded": False}
            return {
                "loaded": True,
                "dataset_id": self.dataset_id,
                "filename": self.filename,
                "uploaded_at": self.uploaded_at,
                "rows": int(len(self.cleaned_df)),
                "raw_rows": int(len(self.raw_df)) if self.raw_df is not None else 0,
                "columns": list(self.raw_df.columns) if self.raw_df is not None else [],
                "mapped_columns": self.mapping,
                "mapping_confidence": self.mapping_confidence,
                "available_fields": [k for k, v in self.mapping.items() if v is not None],
                "validation": self.validation_report,
            }


store = DatasetStore()
