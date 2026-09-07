"""Tests for API client constants and guards."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.ah_connect.api import AhConnectApiClient
from custom_components.ah_connect.auth import AhAuthManager
from custom_components.ah_connect.const import (
    DEFAULT_CLIENT_ID,
    PATH_AUTH_ANONYMOUS,
    PATH_AUTH_REFRESH,
    PATH_AUTH_TOKEN,
)
from custom_components.ah_connect.exceptions import (
    AhApiError,
    AhAuthenticatedModeRequired,
)


def test_appie_go_auth_paths():
    assert PATH_AUTH_ANONYMOUS == "/mobile-auth/v1/auth/token/anonymous"
    assert PATH_AUTH_TOKEN == "/mobile-auth/v1/auth/token"
    assert PATH_AUTH_REFRESH == "/mobile-auth/v1/auth/token/refresh"


def test_default_client_id():
    assert DEFAULT_CLIENT_ID == "appie-ios"


def test_authenticated_required():
    entry = MagicMock()
    entry.data = {"anonymous": True}
    auth = AhAuthManager(MagicMock(), entry)
    api = AhConnectApiClient(MagicMock(), auth, {})
    with pytest.raises(AhAuthenticatedModeRequired):
        api._require_authenticated()


@pytest.mark.asyncio
async def test_convert_pos_product_ids_batches_and_filters_results():
    api = AhConnectApiClient(MagicMock(), MagicMock(), {})
    api._graphql = AsyncMock(
        return_value={"p0": 489280, "p1": "537095", "p2": -1}
    )

    result = await api.convert_pos_product_ids(
        [742886, 67115, 742886, -1, 0, 76502]
    )

    assert result == {742886: 489280, 67115: 537095}
    api._graphql.assert_awaited_once_with(
        "query Convert { "
        "p0: productConvertId(sourceId: 742886) "
        "p1: productConvertId(sourceId: 67115) "
        "p2: productConvertId(sourceId: 76502) }"
    )


@pytest.mark.asyncio
async def test_get_receipt_adds_resolved_webshop_ids():
    auth = MagicMock()
    auth.is_anonymous = False
    api = AhConnectApiClient(MagicMock(), auth, {})
    api._graphql = AsyncMock(
        side_effect=[
            {
                "posReceiptDetails": {
                    "id": "receipt-1",
                    "products": [
                        {
                            "id": 742886,
                            "quantity": 1,
                            "name": "AH PLANT HAM",
                            "amount": {"amount": 1.99},
                        },
                        {
                            "id": 76502,
                            "quantity": 1,
                            "name": "WATERMELOEN",
                            "amount": {"amount": 2.49},
                        },
                    ],
                }
            },
            {"p0": 489280, "p1": -1},
        ]
    )

    receipt = await api.get_receipt("receipt-1")

    assert receipt.items[0].webshop_id == 489280
    assert receipt.items[1].webshop_id == 0


@pytest.mark.asyncio
async def test_get_receipt_continues_when_webshop_id_conversion_fails():
    auth = MagicMock()
    auth.is_anonymous = False
    api = AhConnectApiClient(MagicMock(), auth, {})
    api._graphql = AsyncMock(
        side_effect=[
            {
                "posReceiptDetails": {
                    "id": "receipt-1",
                    "products": [
                        {
                            "id": 742886,
                            "quantity": 1,
                            "name": "AH PLANT HAM",
                            "amount": {"amount": 1.99},
                        }
                    ],
                }
            },
            AhApiError("conversion unavailable"),
        ]
    )

    receipt = await api.get_receipt("receipt-1")

    assert receipt.items[0].product_id == 742886
    assert receipt.items[0].webshop_id == 0
