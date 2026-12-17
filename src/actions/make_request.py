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
from urllib.parse import unquote

import httpx2
from soar_sdk.action_results import MakeRequestOutput
from soar_sdk.exceptions import ActionFailure
from soar_sdk.params import MakeRequestParams, Param

from ..asset import Asset
from ..helpers import get_tls_verification
from ..mxtoolbox_consts import (
    MXTOOLBOX_BASE_URL,
    MXTOOLBOX_DEFAULT_TIMEOUT,
    MXTOOLBOX_ERR_INVALID_TIMEOUT,
    MXTOOLBOX_ERR_REQUEST_TIMEOUT,
    MXTOOLBOX_HTTP_METHODS,
)


class MxToolboxMakeRequestParams(MakeRequestParams):
    endpoint: str = Param(
        description=(
            "MxToolbox API endpoint to call, appended to the base URL "
            f"({MXTOOLBOX_BASE_URL}). Do not include the base URL. "
            "Example: 'Usage' or 'lookup/mx/example.com'"
        ),
        required=True,
    )


def http_action(params: MxToolboxMakeRequestParams, asset: Asset) -> MakeRequestOutput:
    """Make an authenticated request to the MxToolbox API."""
    if params.http_method not in MXTOOLBOX_HTTP_METHODS:
        raise ActionFailure(
            f"Please provide valid input from {MXTOOLBOX_HTTP_METHODS} "
            "in 'http_method' action parameter"
        )

    endpoint = params.endpoint.strip()
    if not endpoint:
        raise ActionFailure("The 'endpoint' parameter must not be empty")
    if endpoint.lower().startswith(("http://", "https://")):
        raise ActionFailure(
            f"Invalid endpoint: {endpoint}. Do not include the base URL."
        )
    path = unquote(endpoint.split("?", 1)[0].split("#", 1)[0])
    if any(segment in {".", ".."} for segment in path.split("/")):
        raise ActionFailure(
            f"Invalid endpoint: {endpoint}. Do not use '.' or '..' path segments."
        )
    url = f"{MXTOOLBOX_BASE_URL}{endpoint.lstrip('/')}"

    headers: dict[str, str] = {}
    if params.headers:
        try:
            user_headers = json.loads(params.headers)
        except json.JSONDecodeError as e:
            raise ActionFailure("The 'headers' parameter must be valid JSON") from e
        if not isinstance(user_headers, dict):
            raise ActionFailure("The 'headers' parameter must be a JSON object")
        for name, value in user_headers.items():
            if not isinstance(value, str):
                raise ActionFailure(f"The value of header '{name}' must be a string")
            if name.lower() != "authorization":
                headers[name] = value
    headers["Authorization"] = asset.api_token

    query_params: dict | str | None = None
    if params.query_parameters:
        try:
            parsed = json.loads(params.query_parameters)
        except json.JSONDecodeError:
            query_params = params.query_parameters.split("#", 1)[0].lstrip("?")
        else:
            if not isinstance(parsed, dict):
                raise ActionFailure(
                    "The 'query_parameters' parameter must be a JSON object "
                    "or a raw query string"
                )
            query_params = parsed

    body = None
    if params.body:
        try:
            body = json.loads(params.body)
        except json.JSONDecodeError as e:
            raise ActionFailure("The 'body' parameter must be valid JSON") from e

    if params.timeout is None:
        timeout = MXTOOLBOX_DEFAULT_TIMEOUT
    elif params.timeout <= 0:
        raise ActionFailure(MXTOOLBOX_ERR_INVALID_TIMEOUT)
    else:
        timeout = params.timeout

    verify = get_tls_verification(params.verify_ssl)

    try:
        request_url = httpx2.URL(url)
        if query_params:
            request_url = request_url.copy_merge_params(query_params)
        with httpx2.Client(verify=verify) as client:
            response = client.request(
                params.http_method,
                request_url,
                headers=headers,
                json=body,
                timeout=timeout,
            )
    except httpx2.TimeoutException:
        raise ActionFailure(
            MXTOOLBOX_ERR_REQUEST_TIMEOUT.format(seconds=timeout)
        ) from None
    except Exception as e:
        raise ActionFailure(f"Request failed: {type(e).__name__}") from None

    return MakeRequestOutput(
        status_code=response.status_code, response_body=response.text
    )
