import sqlite3

db = sqlite3.connect("services/inventory.db")

try:
    db.execute("BEGIN IMMEDIATE")
    row = db.execute(
        "SELECT quantity FROM inventory WHERE product_id=501"
    ).fetchone()

    if row is None:
        raise RuntimeError("Product 501 not found.")

    if row[0] != 0:
        raise RuntimeError(f"Expected zero stock, found {row[0]}. No change made.")

    db.execute(
        "UPDATE inventory SET quantity = quantity + 5 WHERE product_id=501"
    )
    db.commit()

    print("Test replenishment: +5 units")
    print("New stock:", db.execute(
        "SELECT quantity FROM inventory WHERE product_id=501"
    ).fetchone()[0])

except Exception:
    db.rollback()
    raise
finally:
    db.close()
