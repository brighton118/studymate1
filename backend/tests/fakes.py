"""In-memory test doubles for Firestore and ChromaDB.

These fakes implement just enough of the client surface used by the
StudyMate service layer so unit tests can exercise the real business logic
without talking to Google Firestore, ChromaDB, or the network.
"""

from __future__ import annotations

from typing import Any, Iterator


class FakeSnapshot:
    def __init__(self, doc_id: str, data: dict | None, reference: "FakeDocRef") -> None:
        self.id = doc_id
        self._data = data
        self.reference = reference

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict | None:
        return dict(self._data) if self._data is not None else None


class FakeDocRef:
    def __init__(self, collection: "FakeCollection", doc_id: str) -> None:
        self._collection = collection
        self.id = doc_id

    def get(self) -> FakeSnapshot:
        data = self._collection.docs.get(self.id)
        return FakeSnapshot(self.id, data, self)

    def set(self, data: dict) -> None:
        self._collection.docs[self.id] = dict(data)

    def update(self, updates: dict) -> None:
        self._collection.docs[self.id].update(updates)

    def delete(self) -> None:
        self._collection.docs.pop(self.id, None)


class FakeQuery:
    def __init__(self, collection: "FakeCollection", items: list[tuple[str, dict]]) -> None:
        self._collection = collection
        self._items = items

    def where(self, field: str, op: str, value: Any) -> "FakeQuery":
        if op != "==":
            raise NotImplementedError(f"Unsupported operator: {op}")
        filtered = [(doc_id, data) for doc_id, data in self._items if data.get(field) == value]
        return FakeQuery(self._collection, filtered)

    def order_by(self, field: str, direction: str | None = None) -> "FakeQuery":
        reverse = direction == "DESCENDING"
        ordered = sorted(self._items, key=lambda kv: kv[1].get(field), reverse=reverse)
        return FakeQuery(self._collection, ordered)

    def stream(self) -> Iterator[FakeSnapshot]:
        for doc_id, data in list(self._items):
            yield FakeSnapshot(doc_id, dict(data), FakeDocRef(self._collection, doc_id))


class FakeCollection:
    def __init__(self) -> None:
        self.docs: dict[str, dict] = {}

    def _query(self) -> FakeQuery:
        return FakeQuery(self, list(self.docs.items()))

    def document(self, doc_id: str) -> FakeDocRef:
        return FakeDocRef(self, doc_id)

    def where(self, field: str, op: str, value: Any) -> FakeQuery:
        return self._query().where(field, op, value)

    def order_by(self, field: str, direction: str | None = None) -> FakeQuery:
        return self._query().order_by(field, direction)

    def stream(self) -> Iterator[FakeSnapshot]:
        return self._query().stream()


class FakeFirestore:
    def __init__(self) -> None:
        self.collections: dict[str, FakeCollection] = {}

    def collection(self, name: str) -> FakeCollection:
        return self.collections.setdefault(name, FakeCollection())


class FakeChromaCollection:
    """Records calls made by the chroma_service / retrieval layers."""

    def __init__(self, query_result: dict | None = None) -> None:
        self.query_result = query_result or {}
        self.upserts: list[dict] = []
        self.deletes: list[dict] = []
        self.queries: list[dict] = []

    def upsert(self, *, ids: list, documents: list, metadatas: list) -> None:
        self.upserts.append({"ids": ids, "documents": documents, "metadatas": metadatas})

    def delete(self, *, where: dict) -> None:
        self.deletes.append({"where": where})

    def query(self, *, query_texts: list, n_results: int, where: dict) -> dict:
        self.queries.append({"query_texts": query_texts, "n_results": n_results, "where": where})
        return self.query_result
