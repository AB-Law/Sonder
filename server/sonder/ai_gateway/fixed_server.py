"""On a hosted server nobody chooses a model server: see local-model.md."""

from sonder.ai_gateway.schemas import GatewayError


class FixedServerError(GatewayError):
    def __init__(self) -> None:
        super().__init__("On this server nobody can choose a model server.")
