"""NGPIris' HCIHandler, extended for the HCI setups Bonsai runs against."""

from NGPIris import HCIHandler
from requests import Response, post


class BonsaiHCIHandler(HCIHandler):
    """NGPIris 5.6.2's HCIHandler, with realm support as in NGPIris' development version (5.7).

    realm "HCI" (HCI behind Keycloak): the token comes from https://keycloak.<address>,
    and all HCI requests (searches, index lookups) go to https://hci.<address>.
    Anything else, including the default "LOCAL": as before, i.e. the token from
    https://<address>:<auth_port> and requests to https://<address>:<api_port>.
    """

    def __init__(self, credentials: str | dict[str, str], use_ssl: bool = False) -> None:
        super().__init__(credentials, use_ssl)
        fields = self.hci if isinstance(credentials, str) else credentials
        self.realm = fields.get("realm", "LOCAL")
        self.base_address = self.address  # as in the credentials file
        if self.realm == "HCI":
            # NGPIris 5.6.2 sends every HCI request to https://<address>:<api_port>/...
            self.address = f"hci.{self.base_address}"
            self.api_port = "443"

    def request_token(self) -> None:
        """Request a token from HCI, and store it in self.token."""
        match self.realm:
            case "HCI":
                url = f"https://keycloak.{self.base_address}/realms/{self.realm}/protocol/openid-connect/token"
                data = {
                    "grant_type": "client_credentials",
                    "client_id": self.username,
                    "client_secret": self.password,
                    "realm": self.realm,
                }
            case _:  # "LOCAL"
                url = f"https://{self.address}:{self.auth_port}/auth/oauth/"
                data = {
                    "grant_type": "password",
                    "username": self.username,
                    "password": self.password,
                    "scope": "*",
                    "client_secret": "hci-client",
                    "client_id": "hci-client",
                    "realm": "LOCAL",
                }
        try:
            response: Response = post(url, data=data, verify=self.use_ssl, timeout=15)
        except Exception:
            raise ConnectionError(f"The token request made at {url} failed. Please check your connection.") from None
        self.token = response.json()["access_token"]
