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

import ipaddress
from urllib.parse import quote

from soar_sdk.abstract import SOARClient
from soar_sdk.action_results import ActionOutput, OutputField, PermissiveActionOutput
from soar_sdk.exceptions import ActionFailure
from soar_sdk.logging import getLogger
from soar_sdk.params import Param, Params

from ..asset import Asset
from ..helpers import failed_result, lookup_rows
from ..mxtoolbox_consts import (
    MXTOOLBOX_BASE_ENDPOINT_URL,
    MXTOOLBOX_BASE_FIELDS,
    MXTOOLBOX_BASE_URL,
    MXTOOLBOX_DOMAIN_LINK,
    MXTOOLBOX_ERR_INVALID_IP,
    MXTOOLBOX_USING_BASE_URL,
)

logger = getLogger()


class LookupIpParams(Params):
    ip: str = Param(description="IP to query", primary=True, cef_types=["ip", "ipv6"])


class LookupIpOutput(PermissiveActionOutput):
    TTL: str | None = OutputField(example_values=["24 hrs"])
    IP_Address: str | None = OutputField(
        cef_types=["ip", "ipv6"], example_values=["10.1.1.9"]
    )
    Domain_Name: str | None = OutputField(
        cef_types=["domain"], example_values=["example.com"]
    )


class LookupIpSummary(ActionOutput):
    total_objects: int = OutputField(example_values=[4])


def lookup_ip(
    params: LookupIpParams, soar: SOARClient[LookupIpSummary], asset: Asset
) -> list[LookupIpOutput]:
    logger.progress(MXTOOLBOX_USING_BASE_URL.format(base_url=MXTOOLBOX_BASE_URL))
    try:
        ip = ipaddress.ip_address(params.ip).exploded
    except ValueError:
        return failed_result(  # type: ignore[return-value]
            ActionFailure(MXTOOLBOX_ERR_INVALID_IP), "lookup ip", params
        )
    domain = MXTOOLBOX_DOMAIN_LINK.format(domain=quote(ip, safe=":"))
    endpoint = MXTOOLBOX_BASE_ENDPOINT_URL.format(type="ptr", domain=domain)
    try:
        total, rows = lookup_rows(asset, endpoint, [*MXTOOLBOX_BASE_FIELDS, "PTR"])
    except ActionFailure as error:
        return failed_result(error, "lookup ip", params)  # type: ignore[return-value]

    soar.set_summary(LookupIpSummary(total_objects=total))
    soar.set_message(f"Total Objects: {total}")
    return [LookupIpOutput(**row) for row in rows]
