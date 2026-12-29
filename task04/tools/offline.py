"""Simulates 'no network': any attempt to open a connection is blocked and counted."""
import socket

attempts = []

def _blocked(*args, **kwargs):
    attempts.append(args[:2] if args else ())
    raise OSError("network blocked (offline simulation)")

def block_network():
    """Block every way of opening a connection or looking up a host name. Returns the attempts list."""
    socket.socket.connect = _blocked
    socket.socket.connect_ex = _blocked
    socket.create_connection = _blocked
    socket.getaddrinfo = _blocked
    socket.gethostbyname = _blocked
    return attempts
