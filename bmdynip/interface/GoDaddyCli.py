"""Run ordered DNS commands and require successful gddy completion."""

import os
import subprocess

from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.Credentials import Credentials

from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.entity.DnsRecord import DnsRecord


class GoDaddyCli:
    def replace(self, record: DnsRecord) -> None:
        common = [record.domain, "--type", "A", "--name", record.name,
                  "--env", "prod", "--timeout", f"{DBMDynIP.DNS_COMMAND_TIMEOUT}s"]
        delete = [DBMDynIP.GODADDY_CLI, "dns", "delete", *common]
        add = [DBMDynIP.GODADDY_CLI, "dns", "add", *common, "--data", str(record.address)]
        # The runner already runs separately from the Web UI. Finish each command
        # before saving submission state; failures must remain eligible for retry.
        options = {}
        if Configuration.container():
            token = Credentials.mounted(DBMDynIP.CLUSTER_PAT, r"gd_pat_\S+")
            options["env"] = dict(os.environ, GDDY_PAT=token)
        for command in (delete, add):
            subprocess.run(command, stdin=subprocess.DEVNULL, check=True,
                           timeout=DBMDynIP.DNS_PROCESS_TIMEOUT, **options)
