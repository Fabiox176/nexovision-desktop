"""RTSP endpoints. Only explicit private IPv4 hosts, never userinfo in URLs."""
from ipaddress import IPv4Address, IPv4Network
from urllib.parse import urlsplit
import re

NETWORKS = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
PROFILES = {"tapo": "TP-Link Tapo", "hik": "Hikvision / HiLook", "dahua": "Dahua",
            "reolink": "Reolink", "custom": "RTSP"}
RECORDERS = {"hik", "dahua", "reolink"}


def is_local(ip):
    try:
        return isinstance(ip, str) and any(IPv4Address(ip) in net for net in NETWORKS)
    except ValueError:
        return False


def check_path(value):
    if not isinstance(value, str) or len(value) > 384:
        raise ValueError("path")
    path, _, query = value.partition("?")
    if not re.fullmatch(r"/[a-zA-Z0-9._~/+-]*", path) or "//" in path or ".." in path.split("/"):
        raise ValueError("path")
    # Only non-secret, numeric selectors are permitted in persisted query strings.
    if query and not all(re.fullmatch(
        r"(channel|subtype|stream|profile|track|camera|ch|id|type|mode|unicast|tcp)=[0-9]{1,6}",
        item, re.I) for item in query.split("&")):
        raise ValueError("query")
    return value


def split_rtsp(value):
    if any(c.isspace() or ord(c) < 32 for c in value) or '#' in value or '@' in value:
        raise ValueError("URL without credentials required")
    uri = urlsplit(value)
    if uri.scheme != "rtsp" or not is_local(uri.hostname) or uri.port == 0 or uri.netloc.endswith(":"):
        raise ValueError("host")
    path = (uri.path or "/") + ("?" + uri.query if uri.query else "")
    return uri.hostname, uri.port or 554, check_path(path)


def route(profile, channel, stream, path):
    if profile == "tapo":
        return f"/stream{stream}"
    if profile == "hik":
        return f"/Streaming/Channels/{channel}{stream:02}"
    if profile == "dahua":
        return f"/cam/realmonitor?channel={channel}&subtype={stream-1}"
    if profile == "reolink":
        return f"/Preview_{channel:02}_{'main' if stream == 1 else 'sub'}"
    if profile == "custom":
        return check_path(path)
    raise ValueError("profile")
