**Unreleased**
* Converted the app to the Splunk SOAR SDK
* Added a make request action for authenticated calls to the MxToolbox API
* Breaking: the app now requires Splunk SOAR 7.0.0 or later (previously 5.1.0) and Python 3.13 or 3.15 (previously 3.9 or 3.13)
* Fixed the lookup ip action, which failed for every IP address since version 2.0.10
* The app now verifies the MxToolbox server certificate. To trust a proxy CA, set REQUESTS_CA_BUNDLE
