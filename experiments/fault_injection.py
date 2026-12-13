import httpx
class ResponseLossTransport(httpx.BaseTransport):
    def __init__(self, target_path="/orders"):
        self.transport = httpx.HTTPTransport()
        self.target_path = target_path
        self.injected = False
    def handle_request(self, request):
        response = self.transport.handle_request(request)
        if (
            not self.injected
            and request.method == "POST"
            and request.url.path == self.target_path
        ):
            self.injected = True
            response.close()
            print("\n[FAULT INJECTION] Service committed the operation, but the response was lost.")
            raise httpx.ReadError(
                "Injected response loss after service commit",
                request=request
            )
        return response
    def close(self):
        self.transport.close()
