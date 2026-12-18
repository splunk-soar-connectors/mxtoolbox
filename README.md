# MxToolbox

Publisher: Splunk <br>
Connector Version: 2.0.11 <br>
Product Vendor: MxToolbox <br>
Product Name: MxToolbox <br>
Minimum Product Version: 7.0.0

This app implements investigative actions on domains and IPs

### Configuration variables

This table lists the configuration variables required to operate MxToolbox. These variables are specified when configuring a MxToolbox asset in Splunk SOAR.

VARIABLE | REQUIRED | TYPE | DESCRIPTION
-------- | -------- | ---- | -----------
**api_token** | required | password | API token |

### Supported Actions

[test connectivity](#action-test-connectivity) - Validates the asset configuration for connectivity <br>
[make request](#action-make-request) - Make an authenticated request to the MxToolbox API. <br>
[lookup domain](#action-lookup-domain) - Returns the result of a lookup on a specific url <br>
[lookup ip](#action-lookup-ip) - Returns the result of a lookup on a specific ip address

## action: 'test connectivity'

Validates the asset configuration for connectivity

Type: **test** <br>
Read only: **True**

Basic test for app.

#### Action Parameters

No parameters are required for this action

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'make request'

Make an authenticated request to the MxToolbox API.

Type: **generic** <br>
Read only: **False**

'make request' action for the app. Used to handle arbitrary HTTP requests with the app's asset

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**http_method** | required | The HTTP method to use for the request. | string | |
**endpoint** | required | MxToolbox API endpoint to call, appended to the base URL (https://mxtoolbox.com/api/v1/). Do not include the base URL. Example: 'Usage' or 'lookup/mx/example.com' | string | |
**headers** | optional | The headers to send with the request (JSON object). An example is {'Content-Type': 'application/json'} | string | |
**query_parameters** | optional | Parameters to append to the URL (JSON object or query string). An example is ?key=value&key2=value2 | string | |
**body** | optional | The body to send with the request (JSON object). An example is {'key': 'value', 'key2': 'value2'} | string | |
**timeout** | optional | The timeout for the request in seconds. | numeric | |
**verify_ssl** | optional | Whether to verify the SSL certificate. Default is True. | boolean | |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.http_method | string | | |
action_result.parameter.endpoint | string | | |
action_result.parameter.headers | string | | |
action_result.parameter.query_parameters | string | | |
action_result.parameter.body | string | | |
action_result.parameter.timeout | numeric | | |
action_result.parameter.verify_ssl | boolean | | |
action_result.data.\*.status_code | numeric | | 200 404 500 |
action_result.data.\*.response_body | string | | {"key": "value"} |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'lookup domain'

Returns the result of a lookup on a specific url

Type: **investigate** <br>
Read only: **True**

Lookup types in mission control are limited to:<ul><li><b>mx</b></li><li><b>a</b></li><li><b>dns</b></li><li><b>spf</b></li><li><b>txt</b></li><li><b>soa</b></li></ul>For other MxToolbox lookup types, use the make request action.

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**domain** | required | Domain to query | string | `domain` |
**type** | required | Type of domain lookup | string | |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.domain | string | `domain` | |
action_result.parameter.type | string | | |
action_result.data.\*.TTL | string | | 24 hrs |
action_result.data.\*.Status | string | | [Green] |
action_result.data.\*.IP_Address | string | `ip` | 10.1.1.99 |
action_result.data.\*.Domain_Name | string | `domain` | a.iana-server.net |
action_result.data.\*.Type | string | | SOA |
action_result.data.\*.Value | string | | spf1 |
action_result.data.\*.Prefix | string | | |
action_result.data.\*.PrefixDesc | string | | |
action_result.data.\*.Description | string | | v=spf1 -all |
action_result.data.\*.Record | string | | |
action_result.data.\*.Primary_NS | string | | elliott.ns.cloudflare.com |
action_result.data.\*.Responsible_Email | string | | dns@cloudflare.com |
action_result.summary.total_objects | numeric | | 4 |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

## action: 'lookup ip'

Returns the result of a lookup on a specific ip address

Type: **investigate** <br>
Read only: **True**

This action only uses the lookup type of 'ptr'.

#### Action Parameters

PARAMETER | REQUIRED | DESCRIPTION | TYPE | CONTAINS
--------- | -------- | ----------- | ---- | --------
**ip** | required | IP to query | string | `ip` `ipv6` |

#### Action Output

DATA PATH | TYPE | CONTAINS | EXAMPLE VALUES
--------- | ---- | -------- | --------------
action_result.status | string | | success failure |
action_result.message | string | | |
action_result.parameter.ip | string | `ip` `ipv6` | |
action_result.data.\*.TTL | string | | 24 hrs |
action_result.data.\*.IP_Address | string | `ip` `ipv6` | 10.1.1.9 |
action_result.data.\*.Domain_Name | string | `domain` | example.com |
action_result.summary.total_objects | numeric | | 4 |
summary.total_objects | numeric | | 1 |
summary.total_objects_successful | numeric | | 1 |

______________________________________________________________________

Auto-generated Splunk SOAR Connector documentation.

Copyright 2026 Splunk Inc.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing,
software distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and limitations under the License.
