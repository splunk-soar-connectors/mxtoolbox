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


MXTOOLBOX_BASE_URL = "https://mxtoolbox.com/api/v1/"
MXTOOLBOX_BASE_ENDPOINT_URL = "lookup/{type}/{domain}"
MXTOOLBOX_DOMAIN_LINK = "?argument={domain}"
MXTOOLBOX_TEST_CONNECTION_ENDPOINT = "lookup/dns/google.com"
MXTOOLBOX_JSON_RESP_KEY = "Information"
MXTOOLBOX_DEFAULT_TIMEOUT = 30
MXTOOLBOX_LOOKUP_TYPES = ["mx", "a", "dns", "spf", "txt", "soa"]
MXTOOLBOX_BASE_FIELDS = ["Status", "IP Address", "TTL", "Domain Name"]
MXTOOLBOX_TYPE_FIELDS = {
    "spf": ["Prefix", "Type", "Value", "PrefixDesc", "Description"],
    "txt": ["Type", "Record"],
    "soa": ["Type", "Primary NS", "Responsible Email"],
}
MXTOOLBOX_HTTP_METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]

MXTOOLBOX_ERR_FROM_SERVER = "API failed, Status code: {status}, Detail: {detail}"
MXTOOLBOX_ERR_JSON_PARSE = (
    "Unable to parse reply as a Json from URL {url}. raw string reply: '{raw_text}'"
)
MXTOOLBOX_ERR_SERVER_CONNECTION = "Connection failed"
MXTOOLBOX_ERR_REQUEST_TIMEOUT = (
    "The MxToolbox request timed out after {seconds} seconds"
)
MXTOOLBOX_ERR_INVALID_TIMEOUT = "The 'timeout' parameter must be greater than 0"
MXTOOLBOX_ERR_CA_BUNDLE = (
    "Unable to load the CA bundle set in REQUESTS_CA_BUNDLE or CURL_CA_BUNDLE"
)
MXTOOLBOX_ERR_CONNECTIVITY_TEST = "Test Connectivity Failed"
MXTOOLBOX_ERR_LOOKUP_NO_DATA_FOUND = "Lookup did not return any useful information."
MXTOOLBOX_ERR_UNSUPPORTED_TYPE = "Unsupported MxToolbox lookup type"
MXTOOLBOX_ERR_INVALID_DOMAIN = "Please provide a valid domain"
MXTOOLBOX_ERR_INVALID_IP = "Parameter 'ip' must be a valid IPv4 or IPv6 address"
MXTOOLBOX_ERR_NO_LOOKUP_INFORMATION = (
    "MxToolbox response did not contain lookup information"
)
MXTOOLBOX_USING_BASE_URL = "Using url: {base_url}"
MXTOOLBOX_MESSAGE_GET_INCIDENT_TEST = "Querying google.com. . ."
MXTOOLBOX_SUCC_CONNECTIVITY_MESSAGE = (
    "Successfully queried google.com and received a JSON reply."
)
