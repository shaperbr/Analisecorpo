"""Persistência simples das sessões, em JSON por usuário.

Deliberadamente **não** guarda a foto: só o caminho e as métricas derivadas.
Fotos de corpo são dado pessoal sensível (ver ``docs/privacidade-lgpd.md``);
quanto menos cópias existirem, menor o risco. Em produção, troque esta classe
por um repositório com banco cifrado e retenção automática — a interface é a
mesma.
"""

from __future__ import annotations

import json
from dataclasses import fields
from datetime import date
from pathlib import Path

from analisecorpo.models import BodyLandmarks, BodyMetrics, QualityReport, Session


def _only_fields(cls, data: dict) -> dict:
    """Descarta chaves derivadas (propriedades) ao reconstruir a dataclass."""
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in data.items() if k in names}


class SessionStore:
    """Armazena e recupera sessões em ``<root>/<user_id>.json``."""

    def __init__(self, root: str | Path = "data/sessions") -> None:
        self.root = Path(root)

    def _path(self, user_id: str) -> Path:
        # Estrito de propósito: higienizar silenciosamente faria "a/b" e "ab"
        # colidirem no mesmo arquivo — e misturar dados de dois usuários é o
        # pior defeito possível neste sistema.
        if not user_id or not all(c.isalnum() or c in "-_" for c in user_id):
            raise ValueError(
                f"user_id inválido: {user_id!r} (use apenas letras, números, '-' e '_')"
            )
        return self.root / f"{user_id}.json"

    def save(self, session: Session) -> Path:
        """Insere ou atualiza uma sessão, mantendo a lista ordenada por data."""
        path = self._path(session.user_id)
        path.parent.mkdir(parents=True, exist_ok=True)

        records = [s for s in self._raw(session.user_id) if s["session_id"] != session.session_id]
        records.append(session.to_dict())
        records.sort(key=lambda item: item["captured_at"])
        path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def _raw(self, user_id: str) -> list[dict]:
        path = self._path(user_id)
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    def list(self, user_id: str) -> list[Session]:
        """Todas as sessões do usuário, da mais antiga para a mais recente."""
        return [self._deserialize(record) for record in self._raw(user_id)]

    def get(self, user_id: str, session_id: str) -> Session | None:
        for session in self.list(user_id):
            if session.session_id == session_id:
                return session
        return None

    def delete_user(self, user_id: str) -> bool:
        """Apaga tudo de um usuário (direito de exclusão, art. 18 da LGPD)."""
        path = self._path(user_id)
        if path.exists():
            path.unlink()
            return True
        return False

    @staticmethod
    def _deserialize(record: dict) -> Session:
        landmarks = record.get("landmarks")
        return Session(
            session_id=record["session_id"],
            user_id=record["user_id"],
            captured_at=date.fromisoformat(record["captured_at"]),
            metrics=BodyMetrics(**_only_fields(BodyMetrics, record["metrics"])),
            quality=QualityReport(**_only_fields(QualityReport, record["quality"])),
            image_path=record.get("image_path"),
            landmarks=(
                BodyLandmarks(**_only_fields(BodyLandmarks, landmarks)) if landmarks else None
            ),
        )
