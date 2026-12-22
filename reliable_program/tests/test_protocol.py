from unittest.mock import Mock, call

import pytest

from src.protocol import ACCEL, TEMP_PRESSURE, parse_packet, recv_exact


WEATHER_PACKET = bytes.fromhex("0006459588573240 41ab0000 0413 34")
ACCEL_PACKET = bytes.fromhex("0006459588573240 fffffff4 00000000 0000007c 9e")


def test_parse_temperature_and_pressure():
    assert parse_packet(WEATHER_PACKET, TEMP_PRESSURE) == (1765358400123456, 21.375, 1043)


def test_parse_signed_acceleration():
    assert parse_packet(ACCEL_PACKET, ACCEL) == (1765358400123456, -12, 0, 124)


@pytest.mark.parametrize("packet", [b"", WEATHER_PACKET[:-1], WEATHER_PACKET + b"\x00"])
def test_reject_wrong_size(packet):
    assert parse_packet(packet, TEMP_PRESSURE) is None


def test_reject_wrong_checksum():
    damaged = ACCEL_PACKET[:-1] + b"\x9f"
    assert parse_packet(damaged, ACCEL) is None


def test_read_only_remaining_bytes():
    sock = Mock()
    sock.recv.side_effect = [b"gr", b"ant", b"ed"]

    assert recv_exact(sock, 7) == b"granted"
    assert sock.recv.call_args_list == [call(7), call(5), call(2)]


def test_disconnect_in_the_middle():
    sock = Mock()
    sock.recv.side_effect = [b"gr", b""]

    with pytest.raises(ConnectionError):
        recv_exact(sock, 7)
