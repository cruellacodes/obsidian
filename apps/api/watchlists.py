"""Owner-scoped watchlists. All queries bind trusted identity, never client owner IDs."""
from uuid import UUID
import storage

MAX_WALLETS=100
class QuotaExceeded(Exception): pass

def _scope(db,user_id):
    db.execute("SELECT set_config('obsidian.user_id',%s,true)",(str(user_id),))

def list_wallets(user_id: UUID):
    with storage.connect() as db:
        _scope(db,user_id)
        return db.execute("SELECT address, label, created_at FROM obsidian_private.watchlist WHERE user_id=%s ORDER BY created_at DESC,address",(user_id,)).fetchall()

def save_wallet(user_id: UUID,address: str,label: str):
    with storage.connect() as db:
        _scope(db,user_id)
        # Serialize mutations for one account; hash collisions only cause extra serialization.
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(str(user_id),))
        existing=db.execute("SELECT 1 FROM obsidian_private.watchlist WHERE user_id=%s AND address=%s",(user_id,address)).fetchone()
        if not existing:
            count=db.execute("SELECT count(*) AS n FROM obsidian_private.watchlist WHERE user_id=%s",(user_id,)).fetchone()["n"]
            if count>=MAX_WALLETS: raise QuotaExceeded()
        return db.execute("""INSERT INTO obsidian_private.watchlist(user_id,address,label) VALUES (%s,%s,%s)
          ON CONFLICT(user_id,address) DO UPDATE SET label=excluded.label RETURNING address,label,created_at""",(user_id,address,label)).fetchone()

def delete_wallet(user_id: UUID,address: str):
    with storage.connect() as db:
        _scope(db,user_id)
        return db.execute("DELETE FROM obsidian_private.watchlist WHERE user_id=%s AND address=%s",(user_id,address)).rowcount>0
