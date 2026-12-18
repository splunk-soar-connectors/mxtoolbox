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
import os
import ssl
from pathlib import Path

import httpx2
from soar_sdk.action_results import ActionResult
from soar_sdk.exceptions import ActionFailure
from soar_sdk.logging import getLogger
from soar_sdk.params import Params

from .asset import Asset
from .mxtoolbox_consts import (
    MXTOOLBOX_BASE_URL,
    MXTOOLBOX_DEFAULT_TIMEOUT,
    MXTOOLBOX_ERR_CA_BUNDLE,
    MXTOOLBOX_ERR_FROM_SERVER,
    MXTOOLBOX_ERR_JSON_PARSE,
    MXTOOLBOX_ERR_LOOKUP_NO_DATA_FOUND,
    MXTOOLBOX_ERR_NO_LOOKUP_INFORMATION,
    MXTOOLBOX_ERR_REQUEST_TIMEOUT,
    MXTOOLBOX_ERR_SERVER_CONNECTION,
    MXTOOLBOX_JSON_RESP_KEY,
)

logger = getLogger()


def get_tls_verification(verify_ssl: bool = True) -> bool | ssl.SSLContext:
    if not verify_ssl:
        return False
    ca_bundle = os.environ.get("REQUESTS_CA_BUNDLE") or os.environ.get("CURL_CA_BUNDLE")
    if not ca_bundle:
        return True
    try:
        if Path(ca_bundle).is_dir():
            return ssl.create_default_context(capath=ca_bundle)
        return ssl.create_default_context(cafile=ca_bundle)
    except OSError:
        raise ActionFailure(MXTOOLBOX_ERR_CA_BUNDLE) from None


def make_rest_call(asset: Asset, endpoint: str) -> dict:
    logger.progress("Using api key for authentication")
    try:
        with httpx2.Client(
            verify=get_tls_verification(),
            timeout=MXTOOLBOX_DEFAULT_TIMEOUT,
            follow_redirects=False,
        ) as client:
            response = client.get(
                MXTOOLBOX_BASE_URL + endpoint,
                headers={"Authorization": asset.api_token},
            )
    except httpx2.TimeoutException:
        raise ActionFailure(
            MXTOOLBOX_ERR_REQUEST_TIMEOUT.format(seconds=MXTOOLBOX_DEFAULT_TIMEOUT)
        ) from None
    except (httpx2.HTTPError, UnicodeEncodeError) as error:
        raise ActionFailure(
            f"{MXTOOLBOX_ERR_SERVER_CONNECTION}. Error: {type(error).__name__}"
        ) from None

    try:
        resp_json = response.json()
    except ValueError as error:
        raise ActionFailure(
            f"{MXTOOLBOX_ERR_JSON_PARSE.format(url=endpoint, raw_text=response.text)}. Error: {error}"
        ) from None

    if not 200 <= response.status_code <= 299:
        details = json.dumps(resp_json).replace("{", "").replace("}", "")
        raise ActionFailure(
            MXTOOLBOX_ERR_FROM_SERVER.format(
                status=response.status_code, detail=details
            )
        )
    return resp_json


def lookup_rows(
    asset: Asset, endpoint: str, needed: list[str]
) -> tuple[int, list[dict]]:
    response = make_rest_call(asset, endpoint)
    information = (
        response.get(MXTOOLBOX_JSON_RESP_KEY) if isinstance(response, dict) else None
    )
    if not isinstance(information, list):
        raise ActionFailure(MXTOOLBOX_ERR_NO_LOOKUP_INFORMATION)

    rows = []
    for elem in information:
        if not isinstance(elem, dict):
            continue
        row = {
            key.replace(" ", "_"): value for key, value in elem.items() if key in needed
        }
        if row:
            rows.append(row)

    if not information:
        raise ActionFailure(MXTOOLBOX_ERR_LOOKUP_NO_DATA_FOUND)
    return len(information), rows


def failed_result(
    error: ActionFailure, action_name: str, params: Params
) -> ActionResult:
    error.set_action_name(action_name)
    return ActionResult(False, str(error), param=params.model_dump())
