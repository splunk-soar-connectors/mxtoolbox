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

from soar_sdk.abstract import SOARClient
from soar_sdk.app import App
from soar_sdk.exceptions import ActionFailure
from soar_sdk.logging import getLogger

from .actions import register_actions
from .asset import Asset
from .helpers import make_rest_call
from .mxtoolbox_consts import (
    MXTOOLBOX_BASE_URL,
    MXTOOLBOX_ERR_CONNECTIVITY_TEST,
    MXTOOLBOX_MESSAGE_GET_INCIDENT_TEST,
    MXTOOLBOX_SUCC_CONNECTIVITY_MESSAGE,
    MXTOOLBOX_TEST_CONNECTION_ENDPOINT,
    MXTOOLBOX_USING_BASE_URL,
)

logger = getLogger()


def create_mxtoolbox_app() -> App:
    app = App(
        name="MxToolbox",
        app_type="investigative",
        logo="mxtoolbox.svg",
        logo_dark="mxtoolbox_dark.svg",
        product_vendor="MxToolbox",
        product_name="MxToolbox",
        publisher="Splunk",
        appid="c8aa785f-84d8-4528-a123-763b5a243902",
        fips_compliant=True,
        encrypt_cache_state=True,
        encrypt_ingest_state=True,
        asset_cls=Asset,
    )

    @app.test_connectivity()
    def test_connectivity(soar: SOARClient, asset: Asset) -> None:
        """Validates the asset configuration for connectivity"""
        logger.progress(MXTOOLBOX_USING_BASE_URL.format(base_url=MXTOOLBOX_BASE_URL))
        logger.progress(MXTOOLBOX_MESSAGE_GET_INCIDENT_TEST)
        try:
            make_rest_call(asset, MXTOOLBOX_TEST_CONNECTION_ENDPOINT)
        except ActionFailure as error:
            raise ActionFailure(
                f"{error.message}. {MXTOOLBOX_ERR_CONNECTIVITY_TEST}"
            ) from None
        logger.progress(MXTOOLBOX_SUCC_CONNECTIVITY_MESSAGE)

    return register_actions(app)


app: App = create_mxtoolbox_app()


if __name__ == "__main__":
    app.cli()
