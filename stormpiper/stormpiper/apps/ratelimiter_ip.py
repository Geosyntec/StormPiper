import logging
from typing import Tuple

from stormpiper.core.config import settings
from .ratelimiter.auths import EmptyInformation
from .ratelimiter.types import Scope

logging.basicConfig(level=settings.LOGLEVEL)
logger = logging.getLogger(__name__)


async def client_ip(scope: Scope) -> Tuple[str, str]:
    """
    parse ip
    """

    ip = None
    group = "default"

    # get IP address
    if scope["client"]:
        ip, _ = tuple(scope["client"])

    else:  # pragma: no cover
        for name, value in scope["headers"]:
            if name == b"x-real-ip":
                ip = value.decode("utf8")

    if ip is None:
        raise EmptyInformation(scope)  # pragma: no cover

    # check if malicious traffic
    bad_keys = [
        ".php",
        "wp-admin",
        "wp-content",
        "wp-includes",
        "wp-user",
        ".env",
        "env.production",
    ]
    for k in bad_keys:  # pragma: no cover
        if k in scope["path"]:
            group = "malicious"
            logger.warning(
                f"  BLOCKED malicious IP: {ip}; REASON contains bad key: {k}"
            )
            break

    logger.warning(f"found {ip} in group {group}")

    return ip, group
