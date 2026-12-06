"""In-memory anti-spam state: the frequency cap and the dismissal list.

MVP: this is just two dicts, and it is lost when the server restarts.
FINALS: needs a persistent per-passenger store (see app-demo/docs/FINALS.md).
"""


class SessionState:
    def __init__(self) -> None:
        self._sent: dict[tuple[str, str], int] = {}
        self._dismissed: set[tuple[str, str]] = set()

    def reset(self) -> None:
        self._sent.clear()
        self._dismissed.clear()

    # --- frequency cap (push channels only) ---
    def can_send(self, pnr_id: str, stage: str, cap: int) -> bool:
        return self._sent.get((pnr_id, stage), 0) < cap

    def mark_sent(self, pnr_id: str, stage: str) -> None:
        key = (pnr_id, stage)
        self._sent[key] = self._sent.get(key, 0) + 1

    def sent_count(self, pnr_id: str, stage: str) -> int:
        return self._sent.get((pnr_id, stage), 0)

    # --- dismissals (all channels) ---
    def dismiss(self, pnr_id: str, offer_id: str) -> None:
        self._dismissed.add((pnr_id, offer_id))

    def is_dismissed(self, pnr_id: str, offer_id: str) -> bool:
        return (pnr_id, offer_id) in self._dismissed
