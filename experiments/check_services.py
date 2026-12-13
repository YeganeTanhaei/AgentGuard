import httpx
services = {
    "ORDER": "http://127.0.0.1:8001/docs",
    "INVENTORY": "http://127.0.0.1:8002/docs",
    "PAYMENT": "http://127.0.0.1:8003/docs"
}
for name, url in services.items():
    try:
        response = httpx.get(url, timeout=3)
        print(name, "ONLINE" if response.status_code == 200 else response.status_code)
    except Exception as exc:
        print(name, "OFFLINE:", str(exc))
