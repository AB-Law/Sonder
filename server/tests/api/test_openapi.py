from sonder.api.app import create_app


def test_client_function_names_come_from_the_tag_and_handler() -> None:
    paths = create_app().openapi()["paths"]

    assert paths["/health"]["get"]["operationId"] == "health_alive"
    assert paths["/health/ready"]["get"]["operationId"] == "health_ready"
