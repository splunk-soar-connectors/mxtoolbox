# Copyright (c) 2016-2026 Splunk Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import json
from unittest.mock import MagicMock

import httpx2
import pytest
from soar_sdk.exceptions import ActionFailure

from src import helpers
from src.actions.lookup_domain import LookupDomainParams, lookup_domain
from src.actions.lookup_ip import LookupIpParams, lookup_ip
from src.actions.make_request import MxToolboxMakeRequestParams, http_action
from src.app import create_mxtoolbox_app
from src.asset import Asset

API_TOKEN = "test-api-token"  # pragma: allowlist secret
INFORMATION_OK = {
    "Information": [
        {
            "Status": "[Green]",
            "IP Address": "10.1.1.99",
            "TTL": "24 hrs",
            "Domain Name": "a.iana-server.net",
            "Extra": "ignored",
        },
        {
            "Status": "[Green]",
            "IP Address": "10.1.1.100",
            "TTL": "24 hrs",
            "Domain Name": "b.iana-server.net",
        },
    ]
}
PTR_OK = {
    "Information": [
        {
            "IP Address": "8.8.8.8",
            "TTL": "24 hrs",
            "Domain Name": "dns.google",
            "PTR": "dns.google",
        }
    ]
}


@pytest.fixture
def asset() -> Asset:
    return Asset.model_construct(api_token=API_TOKEN)


def _install_transport(monkeypatch, handler) -> dict:
    real_client = httpx2.Client
    captured: dict = {}

    def factory(**kwargs):
        captured.update(kwargs)
        return real_client(transport=httpx2.MockTransport(handler), **kwargs)

    monkeypatch.setattr(httpx2, "Client", factory)
    return captured


def _make_request_params(**overrides) -> MxToolboxMakeRequestParams:
    values = {"http_method": "GET", "endpoint": "Usage"}
    values.update(overrides)
    return MxToolboxMakeRequestParams(**values)


def test_lookup_request_shape(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("Authorization")
        return httpx2.Response(200, json=INFORMATION_OK)

    captured = _install_transport(monkeypatch, handler)
    result = helpers.make_rest_call(asset, "lookup/dns/example.com")

    assert result == INFORMATION_OK
    assert seen["path"] == "/api/v1/lookup/dns/example.com"
    assert seen["auth"] == API_TOKEN
    assert captured["verify"] is True
    assert captured["timeout"] == 30
    assert captured["follow_redirects"] is False


def test_api_error_message(monkeypatch, asset):
    _install_transport(
        monkeypatch,
        lambda request: httpx2.Response(401, json={"Error": "Invalid ApiKey"}),
    )
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message == (
        'API failed, Status code: 401, Detail: "Error": "Invalid ApiKey"'
    )


def test_non_json_response_message(monkeypatch, asset):
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(502, text="bad gateway")
    )
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message.startswith(
        "Unable to parse reply as a Json from URL lookup/dns/example.com. "
        "raw string reply: 'bad gateway'. Error: "
    )


def test_connection_error_message(monkeypatch, asset):
    def handler(request):
        raise httpx2.ConnectError("boom", request=request)

    _install_transport(monkeypatch, handler)
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message == "Connection failed. Error: ConnectError"


def test_invalid_token_is_not_leaked(monkeypatch, asset):
    asset.api_token = "t\u00f6ken-secret"  # pragma: allowlist secret
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(200, json=INFORMATION_OK)
    )
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message == "Connection failed. Error: UnicodeEncodeError"
    assert "secret" not in exc.value.message


def test_redirect_is_not_success(monkeypatch, asset):
    _install_transport(
        monkeypatch,
        lambda request: httpx2.Response(
            302, headers={"Location": "/elsewhere"}, json={"Error": "moved"}
        ),
    )
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message.startswith("API failed, Status code: 302")


def test_timeout_message(monkeypatch, asset):
    def handler(request):
        raise httpx2.ReadTimeout("timed out", request=request)

    _install_transport(monkeypatch, handler)
    with pytest.raises(ActionFailure) as exc:
        helpers.make_rest_call(asset, "lookup/dns/example.com")
    assert exc.value.message == "The MxToolbox request timed out after 30 seconds"


def test_missing_ca_bundle_file_is_a_clean_failure(monkeypatch, tmp_path):
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(tmp_path / "missing.pem"))
    with pytest.raises(ActionFailure) as exc:
        helpers.get_tls_verification()
    assert exc.value.message == (
        "Unable to load the CA bundle set in REQUESTS_CA_BUNDLE or CURL_CA_BUNDLE"
    )


def test_ca_bundle_env_is_used(monkeypatch, tmp_path):
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(tmp_path))
    created = {}

    def fake_context(**kwargs):
        created.update(kwargs)
        return "context"

    monkeypatch.setattr(helpers.ssl, "create_default_context", fake_context)

    assert helpers.get_tls_verification() == "context"
    assert created == {"capath": str(tmp_path)}
    assert helpers.get_tls_verification(False) is False


def test_lookup_domain_success(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        return httpx2.Response(200, json=INFORMATION_OK)

    _install_transport(monkeypatch, handler)
    soar = MagicMock()
    output = lookup_domain(
        LookupDomainParams(domain="example.com", type="dns"), soar, asset
    )

    assert seen["path"] == "/api/v1/lookup/dns/example.com"
    assert len(output) == 2
    assert output[0].IP_Address == "10.1.1.99"
    assert "Extra" not in output[0].model_dump()
    assert soar.set_summary.call_args.args[0].total_objects == 2
    soar.set_message.assert_called_once_with("Total Objects: 2")


def test_lookup_domain_type_specific_fields(monkeypatch, asset):
    payload = {
        "Information": [
            {"Type": "SOA", "Primary NS": "ns1.example.com", "Ignored": "x"}
        ]
    }
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, json=payload))
    output = lookup_domain(
        LookupDomainParams(domain="example.com", type="soa"), MagicMock(), asset
    )

    assert output[0].model_dump()["Primary_NS"] == "ns1.example.com"
    assert "Ignored" not in output[0].model_dump()


@pytest.mark.parametrize("domain", [".", ".."])
def test_lookup_domain_rejects_dot_segments(monkeypatch, asset, domain):
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(200, json=INFORMATION_OK)
    )
    result = lookup_domain(
        LookupDomainParams(domain=domain, type="dns"), MagicMock(), asset
    )

    assert result.get_status() is False
    assert result.get_message() == (
        "Action failure in lookup domain: Please provide a valid domain"
    )
    assert result.get_param() == {"domain": domain, "type": "dns"}


def test_lookup_domain_unsupported_type(monkeypatch, asset):
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(200, json=INFORMATION_OK)
    )
    result = lookup_domain(
        LookupDomainParams(domain="example.com", type="ptr"), MagicMock(), asset
    )

    assert result.get_status() is False
    assert result.get_message() == (
        "Action failure in lookup domain: Unsupported MxToolbox lookup type"
    )


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"Information": []}, "Lookup did not return any useful information."),
        ({}, "MxToolbox response did not contain lookup information"),
        ([], "MxToolbox response did not contain lookup information"),
    ],
)
def test_lookup_domain_unexpected_response(monkeypatch, asset, payload, message):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, json=payload))
    result = lookup_domain(
        LookupDomainParams(domain="example.com", type="dns"), MagicMock(), asset
    )

    assert result.get_status() is False
    assert result.get_message() == f"Action failure in lookup domain: {message}"


def test_lookup_ip_request_keeps_query_string_intact(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["argument"] = request.url.params.get("argument")
        return httpx2.Response(200, json=PTR_OK)

    _install_transport(monkeypatch, handler)
    soar = MagicMock()
    output = lookup_ip(LookupIpParams(ip="8.8.8.8"), soar, asset)

    assert seen["path"] == "/api/v1/lookup/ptr/"
    assert seen["argument"] == "8.8.8.8"
    assert output[0].model_dump()["PTR"] == "dns.google"
    assert soar.set_summary.call_args.args[0].total_objects == 1
    soar.set_message.assert_called_once_with("Total Objects: 1")


def test_lookup_ip_v6_is_sent_exploded(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["argument"] = request.url.params.get("argument")
        return httpx2.Response(200, json=PTR_OK)

    _install_transport(monkeypatch, handler)
    lookup_ip(LookupIpParams(ip="2001:480:430:dddd::246:9"), MagicMock(), asset)

    assert seen["argument"] == "2001:0480:0430:dddd:0000:0000:0246:0009"


@pytest.mark.parametrize("ip", ["not-an-ip", "999.1.1.1", "example.com"])
def test_lookup_ip_rejects_invalid_ip(monkeypatch, asset, ip):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, json=PTR_OK))
    result = lookup_ip(LookupIpParams(ip=ip), MagicMock(), asset)

    assert result.get_status() is False
    assert result.get_message() == (
        "Action failure in lookup ip: "
        "Parameter 'ip' must be a valid IPv4 or IPv6 address"
    )
    assert result.get_param() == {"ip": ip}


def test_lookup_skips_rows_that_are_not_objects(monkeypatch, asset):
    payload = {"Information": [INFORMATION_OK["Information"][0], None]}
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, json=payload))
    soar = MagicMock()
    output = lookup_domain(
        LookupDomainParams(domain="example.com", type="dns"), soar, asset
    )

    assert len(output) == 1
    assert output[0].IP_Address == "10.1.1.99"


def test_make_request_returns_status_and_body(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["method"] = request.method
        seen["auth"] = request.headers.get("Authorization")
        return httpx2.Response(200, text="payload")

    captured = _install_transport(monkeypatch, handler)
    output = http_action(_make_request_params(endpoint="/Usage"), asset)

    assert output.status_code == 200
    assert output.response_body == "payload"
    assert seen["method"] == "GET"
    assert seen["url"] == "https://mxtoolbox.com/api/v1/Usage"
    assert seen["auth"] == API_TOKEN
    assert captured["verify"] is True


def test_make_request_http_error_is_not_a_failure(monkeypatch, asset):
    _install_transport(monkeypatch, lambda request: httpx2.Response(404, text="nope"))
    output = http_action(_make_request_params(endpoint="doesnotexist"), asset)

    assert output.status_code == 404
    assert output.response_body == "nope"


def test_make_request_does_not_follow_redirects(monkeypatch, asset):
    def handler(request):
        return httpx2.Response(301, headers={"Location": "/elsewhere"}, text="moved")

    _install_transport(monkeypatch, handler)
    output = http_action(_make_request_params(), asset)

    assert output.status_code == 301


@pytest.mark.parametrize("header_name", ["Authorization", "authorization"])
def test_make_request_user_authorization_is_replaced(monkeypatch, asset, header_name):
    seen = {}

    def handler(request):
        seen["auth"] = request.headers.get_list("Authorization")
        return httpx2.Response(200, text="ok")

    _install_transport(monkeypatch, handler)
    http_action(_make_request_params(headers=json.dumps({header_name: "wrong"})), asset)

    assert seen["auth"] == [API_TOKEN]


def test_make_request_query_parameters_and_body(monkeypatch, asset):
    seen = {}

    def handler(request):
        seen["params"] = dict(request.url.params)
        seen["body"] = json.loads(request.content)
        return httpx2.Response(200, text="ok")

    _install_transport(monkeypatch, handler)
    http_action(
        _make_request_params(
            http_method="POST",
            endpoint="lookup/mx/example.com",
            query_parameters='{"a": "1"}',
            body='{"b": 2}',
        ),
        asset,
    )

    assert seen["params"] == {"a": "1"}
    assert seen["body"] == {"b": 2}


def test_make_request_verify_ssl_flag(monkeypatch, asset):
    captured = _install_transport(
        monkeypatch, lambda request: httpx2.Response(200, text="ok")
    )
    http_action(_make_request_params(verify_ssl=False), asset)

    assert captured["verify"] is False


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {"endpoint": "https://mxtoolbox.com/api/v1/Usage"},
            (
                "Invalid endpoint: https://mxtoolbox.com/api/v1/Usage. "
                "Do not include the base URL."
            ),
        ),
        ({"headers": "not-json"}, "The 'headers' parameter must be valid JSON"),
        ({"body": "not-json"}, "The 'body' parameter must be valid JSON"),
    ],
)
def test_make_request_validation_failures(monkeypatch, asset, overrides, message):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, text="ok"))
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(**overrides), asset)

    assert exc.value.message == message


@pytest.mark.parametrize(
    "endpoint", ["../../Usage", "lookup/../../Usage", "./Usage", "%2e%2e/%2E%2E/Usage"]
)
def test_make_request_rejects_dot_segments(monkeypatch, asset, endpoint):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, text="ok"))
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(endpoint=endpoint), asset)

    assert exc.value.message == (
        f"Invalid endpoint: {endpoint}. Do not use '.' or '..' path segments."
    )


@pytest.mark.parametrize(
    ("endpoint", "message"),
    [
        ("   ", "The 'endpoint' parameter must not be empty"),
        (
            "HTTPS://mxtoolbox.com/api/v1/Usage",
            (
                "Invalid endpoint: HTTPS://mxtoolbox.com/api/v1/Usage. "
                "Do not include the base URL."
            ),
        ),
    ],
)
def test_make_request_rejects_bad_endpoint(monkeypatch, asset, endpoint, message):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, text="ok"))
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(endpoint=endpoint), asset)

    assert exc.value.message == message


@pytest.mark.parametrize("timeout", [0, -1])
def test_make_request_rejects_non_positive_timeout(monkeypatch, asset, timeout):
    _install_transport(monkeypatch, lambda request: httpx2.Response(200, text="ok"))
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(timeout=timeout), asset)

    assert exc.value.message == "The 'timeout' parameter must be greater than 0"


def test_make_request_timeout_message(monkeypatch, asset):
    def handler(request):
        raise httpx2.ReadTimeout("timed out", request=request)

    _install_transport(monkeypatch, handler)
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(timeout=5), asset)

    assert exc.value.message == "The MxToolbox request timed out after 5 seconds"


def test_make_request_connection_error_does_not_leak_token(monkeypatch, asset):
    def handler(request):
        raise httpx2.ConnectError("boom", request=request)

    _install_transport(monkeypatch, handler)
    with pytest.raises(ActionFailure) as exc:
        http_action(_make_request_params(), asset)

    assert exc.value.message == "Request failed: ConnectError"
    assert API_TOKEN not in exc.value.message


def _connectivity_handler(asset):
    app = create_mxtoolbox_app()
    app._asset = asset
    return app, app.actions_manager.get_action("test_connectivity")


def test_test_connectivity_success(monkeypatch, asset):
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(200, json=INFORMATION_OK)
    )
    _app, handler = _connectivity_handler(asset)

    assert handler(None, soar=MagicMock()) is True


def test_test_connectivity_failure_message(monkeypatch, asset):
    _install_transport(
        monkeypatch, lambda request: httpx2.Response(502, text="bad gateway")
    )
    app, handler = _connectivity_handler(asset)

    assert handler(None, soar=MagicMock()) is False
    assert (
        app.actions_manager.get_results()[-1]
        .get_message()
        .endswith("Test Connectivity Failed")
    )
