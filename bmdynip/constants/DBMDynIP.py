"""Shared BMDynIP constants."""

from typing import Final


class DBMDynIP:
    VERSION: Final[str] = "4.0.0"
    CMDB_TYPE: Final[str] = "application"
    CMDB_SUBTYPE: Final[str] = "Dynamic DNS Service"
    CMDB_SUPPLIER: Final[str] = "Nadim-Daniel"
    CMDB_CODENAME: Final[str] = "Gatekeeper"
    CMDB_COMPONENTS: Final[tuple[tuple[str, str], ...]] = (
        ("Configuration", "conf"),
        ("Saved state", "data"),
    )
    CMDB_DATABASES: Final[tuple[tuple[str, str], ...]] = (("BMDynIP", "bmdynip"),)
    CMDB_NETWORK: Final[tuple[tuple[str, str, int], ...]] = (("http", "0.0.0.0", 49700),)
    WEB_REQUEST_TIMEOUT: Final[int] = 15
    ACCESS_DIRECTORY: Final[str] = "/etc/bmdynip/access"
    WEB_READY_PATH: Final[str] = "/ready"
    WEB_RUNNER_TIMEOUT: Final[int] = 600
    WEB_SERVICE_FILE: Final[str] = "/etc/systemd/system/bmdynip-web.service"
    SYSTEMCTL: Final[str] = "/usr/bin/systemctl"
    INSTALL_DIR: Final[str] = "/opt/prod/bmdynip"
    STATUS_MESSAGES_FILE: Final[str] = "status-messages.json"
    CREDENTIALS_FILE: Final[str] = "/etc/bmdynip/auto.env"
    ROOT_CREDENTIALS_FILE: Final[str] = "/root/.godaddy-cli"
    GODADDY_CREDENTIAL_NAME: Final[str] = ".godaddy-cli"
    CLUSTER_HOST: Final[str] = "db.lab.osoyalce.com"
    CLUSTER_CA: Final[str] = "/etc/ipa/ca.crt"
    CLUSTER_PASSWORD: Final[str] = "/run/secrets/bmdynip-database/value"
    CLUSTER_PAT: Final[str] = "/run/secrets/bmdynip-godaddy/value"
    DATABASE_ENV: Final[str] = "/etc/bmdynip/database.env"
    DATABASE_USER: Final[str] = "bmdynip"
    MARIADB: Final[str] = "/usr/bin/mariadb"
    IP_COMMAND: Final[str] = "/usr/sbin/ip"
    DISCOVERY_TIMEOUT: Final[int] = 10
    ROUTE_TARGET: Final[str] = "1.1.1.1"
    CRON_FILE: Final[str] = "/etc/cron.d/bmdynip"
    GODADDY_CLI: Final[str] = "/opt/prod/godaddy-cli/gddy"
    DNS_COMMAND_TIMEOUT: Final[int] = 60
    DNS_PROCESS_TIMEOUT: Final[int] = 65
    WEB_BODY_LIMIT: Final[int] = 1024
    PUBLIC_IP_CONNECT_TIMEOUT: Final[int] = 10
    PUBLIC_IP_REQUEST_TIMEOUT: Final[int] = 20
    PUBLIC_IP_PROCESS_TIMEOUT: Final[int] = 25
    GETENT: Final[str] = "/usr/bin/getent"
    DNS_LOOKUP_TIMEOUT: Final[int] = 3
    CRON_SCHEDULE: Final[str] = "*/5 * * * *"
    PUBLIC_IP_URLS: Final[tuple[str, ...]] = (
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
    )
