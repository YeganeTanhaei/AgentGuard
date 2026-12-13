import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard.services import data_reader as d
print("SERVICES:", d.services())
print("OPERATIONS:", len(d.operations()))
print("CHECKPOINTS:", len(d.checkpoints()))
print("WORKFLOWS:", len(d.workflows()))
print("ORDERS:", len(d.orders()))
print("INVENTORY:", len(d.inventory()))
print("RESERVATIONS:", len(d.reservations()))
print("PAYMENTS:", len(d.payments()))
