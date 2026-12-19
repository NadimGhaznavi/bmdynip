"""Construct database connections at application entry points."""

from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.constants.DDbMgr import DDbMgr
from bmdynip.container.interface.DbMgr import DbMgr as ClusterDbMgr
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.Credentials import Credentials
from bmdynip.interface.DatabaseEnvironment import DatabaseEnvironment
from bmdynip.interface.DbMgr import DbMgr


def open_database() -> DbMgr | ClusterDbMgr:
    if Configuration.container():
        return ClusterDbMgr(host=DBMDynIP.CLUSTER_HOST, port=DDbMgr.PORT,
                            user=DBMDynIP.DATABASE_USER, database=dict(DBMDynIP.CMDB_DATABASES)["BMDynIP"],
                            password=Credentials.mounted(DBMDynIP.CLUSTER_PASSWORD, "[0-9a-f]{64}"),
                            ssl_ca=DBMDynIP.CLUSTER_CA)
    return DbMgr(DatabaseEnvironment.read())
