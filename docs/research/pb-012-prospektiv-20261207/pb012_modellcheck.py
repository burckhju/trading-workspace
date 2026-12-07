#!/usr/bin/env python3
"""Prüft die aktuelle FT-005-Modellauflösung über den installierten Scanner.

Auf dem Linux-PC mit laufendem Trading Workspace:
docker exec -i trading-workspace-backend-1 python -B - < ~/Downloads/pb012_modellcheck.py

Die Abfrage liest in einer schreibgeschützten PostgreSQL-Transaktion. Die
Datenbankuhr liefert den Prüfzeitpunkt. Für einen späteren Marktlauf zählt
der Kenntniszeitpunkt des vollständigen Imports.
"""

import asyncio
import sys
from datetime import timezone

from sqlalchemy import text

from app.core.config import get_settings
from app.database.manager import DatabaseManager
from app.features.scanner.api import _governance


async def check_model():
    # Bei aktivierter SQL-Protokollierung sollen hier keine privaten Details ausgegeben werden.
    settings = get_settings().model_copy(update={"database_echo": False})
    database = DatabaseManager(settings)
    try:
        async with database.session_context() as session:
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
            known_at = await session.scalar(text("SELECT transaction_timestamp()"))
            rules, _, governance = await _governance(session, known_at)
    finally:
        await database.dispose()

    checked_at = known_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
    if rules is not None and governance["status"] == "EXECUTABLE":
        return (
            f"FT-005=AUSFÜHRBAR | Version={rules.model_version} | "
            f"aktiviert={governance['activated_at']} | geprüft={checked_at}"
        )
    if governance.get("reason") == "governed model not found":
        status = "NICHT REGISTRIERT"
    elif "reason" not in governance:
        status = "KEINE AKTIVIERUNG"
    else:
        status = "NICHT AUSFÜHRBAR"
    return f"FT-005={status} | geprüft={checked_at}"


if __name__ == "__main__":
    try:
        print(asyncio.run(check_model()))
    except Exception:
        print("FT-005=UNGEPRÜFT | Modellabfrage im Backend fehlgeschlagen.", file=sys.stderr)
        sys.exit(1)
