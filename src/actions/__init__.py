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

from soar_sdk.app import App

from .lookup_domain import LookupDomainSummary, lookup_domain
from .lookup_ip import LookupIpSummary, lookup_ip
from .make_request import http_action


def register_actions(app: App) -> App:
    app.make_request()(http_action)
    app.action(
        description="Returns the result of a lookup on a specific url",
        verbose="Lookup types in mission control are limited to:<ul><li><b>mx</b></li><li><b>a</b></li><li><b>dns</b></li><li><b>spf</b></li><li><b>txt</b></li><li><b>soa</b></li></ul>There is support from MxToolbox for other types of lookups which can be specified within a playbook.",
        action_type="investigate",
        read_only=True,
        render_as="json",
        summary_type=LookupDomainSummary,
    )(lookup_domain)
    app.action(
        description="Returns the result of a lookup on a specific ip address",
        verbose="This action only uses the lookup type of 'ptr'.",
        action_type="investigate",
        read_only=True,
        render_as="json",
        summary_type=LookupIpSummary,
    )(lookup_ip)
    return app
