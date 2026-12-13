import sqlite3

db = sqlite3.connect("services/inventory.db")

print("--- CURRENT INVENTORY ---")
print(db.execute(
    "SELECT * FROM inventory WHERE product_id=501"
).fetchall())

print("\n--- EXISTING RESERVATIONS ---")
print(db.execute(
    "SELECT reservation_id, idempotency_key, product_id, quantity FROM reservations WHERE product_id=501"
).fetchall())

db.close()
