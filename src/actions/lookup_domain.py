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
    MXTOOLBOX_ERR_INVALID_DOMAIN,
    MXTOOLBOX_ERR_UNSUPPORTED_TYPE,
    MXTOOLBOX_LOOKUP_TYPES,
    MXTOOLBOX_TYPE_FIELDS,
    MXTOOLBOX_USING_BASE_URL,
)

logger = getLogger()


class LookupDomainParams(Params):
    domain: str = Param(
        description="Domain to query", primary=True, cef_types=["domain"]
    )
    type: str = Param(
        description="Type of domain lookup", value_list=MXTOOLBOX_LOOKUP_TYPES
    )


class LookupDomainOutput(PermissiveActionOutput):
    TTL: str | None = OutputField(example_values=["24 hrs"])
    Status: str | None = OutputField(example_values=["[Green]"])
    IP_Address: str | None = OutputField(cef_types=["ip"], example_values=["10.1.1.99"])
    Domain_Name: str | None = OutputField(
        cef_types=["domain"], example_values=["a.iana-server.net"]
    )
    Type: str | None = OutputField(example_values=["SOA"])
    Value: str | None = OutputField(example_values=["spf1"])
    Prefix: str | None = None
    PrefixDesc: str | None = None
    Description: str | None = OutputField(example_values=["v=spf1 -all"])
    Record: str | None = None
    Primary_NS: str | None = OutputField(example_values=["elliott.ns.cloudflare.com"])
    Responsible_Email: str | None = OutputField(example_values=["dns@cloudflare.com"])


class LookupDomainSummary(ActionOutput):
    total_objects: int = OutputField(example_values=[4])


def lookup_domain(
    params: LookupDomainParams, soar: SOARClient[LookupDomainSummary], asset: Asset
) -> list[LookupDomainOutput]:
    logger.progress(MXTOOLBOX_USING_BASE_URL.format(base_url=MXTOOLBOX_BASE_URL))
    try:
        command = params.type
        if command not in MXTOOLBOX_LOOKUP_TYPES:
            raise ActionFailure(MXTOOLBOX_ERR_UNSUPPORTED_TYPE)
        domain = params.domain
        if domain in {".", ".."}:
            raise ActionFailure(MXTOOLBOX_ERR_INVALID_DOMAIN)

        endpoint = MXTOOLBOX_BASE_ENDPOINT_URL.format(
            type=command, domain=quote(domain, safe="")
        )
        needed = MXTOOLBOX_BASE_FIELDS + MXTOOLBOX_TYPE_FIELDS.get(command, [])
        total, rows = lookup_rows(asset, endpoint, needed)
    except ActionFailure as error:
        return failed_result(error, "lookup domain", params)  # type: ignore[return-value]

    soar.set_summary(LookupDomainSummary(total_objects=total))
    soar.set_message(f"Total Objects: {total}")
    return [LookupDomainOutput(**row) for row in rows]
