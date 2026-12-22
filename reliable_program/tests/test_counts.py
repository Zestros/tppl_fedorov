from threading import Event

from src.collector import format_summary
from src.csv_writer import CsvWriter
from src.protocol import ACCEL
from src.request import Request


def test_received_counts_bad_packets_and_valid_counts_repeats():
    output = CsvWriter("accel.csv", ("timestamp_us", "x", "y", "z"), ACCEL)
    worker = Request("localhost", 5124, output, Event())
    payload = ACCEL.pack(1, 2, 3, 4)
    worker.process_packet(payload + b"\x0a")
    worker.process_packet(payload + b"\x00")
    worker.process_packet(payload + b"\x0a")

    assert worker.received == 3
    assert worker.valid == 2
    assert output.queue.get_nowait() == (1, 2, 3, 4)
    assert output.queue.get_nowait() == (1, 2, 3, 4)
    assert output.queue.empty()


def test_summary_counts_saved_once_per_server():
    output = CsvWriter("accel.csv", ("timestamp_us", "x", "y", "z"), ACCEL)
    first = Request("localhost", 5124, output, Event())
    second = Request("localhost", 5124, output, Event())
    first.received, first.valid = 5, 4
    second.received, second.valid = 3, 2

    summary = format_summary("server2", [first, second], saved=5)

    assert summary == "server2: received=8, valid=6, saved=5"
