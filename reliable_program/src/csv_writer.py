import csv
import os
import struct
import sys
from pathlib import Path
from queue import Full, Queue
from threading import Event
from time import time_ns


class CsvWriter:

    def __init__(self, filename: str, header: tuple, layout: struct.Struct):
        self.filename = filename
        self.header = header
        self.layout = layout
        self.queue = Queue(maxsize=1024)
        self.failed = Event()
        self.saved = 0

    def put(self, data: tuple | None) -> None:
        while not self.failed.is_set():
            try:
                self.queue.put(data, timeout=0.1)
                return
            except Full:
                continue

    def __call__(self) -> None:
        try:
            self.write_rows()
        except Exception as error:
            self.failed.set()
            print(f"Ошибка записи {self.filename} — {error}", file=sys.stderr)

    def write_rows(self) -> None:
        seen: set[bytes] = set()

        path = Path(self.filename)
        if path.is_file():
            path.rename(f"{path}.{time_ns()}.bak")

        with path.open("x", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(self.header)
            file.flush()

            while True:
                data = self.queue.get()
                if data is None:
                    break

                key = self.layout.pack(*(value or 0 for value in data))
                if key in seen:
                    continue

                writer.writerow(data)
                file.flush()
                seen.add(key)
                self.saved += 1

            os.fsync(file.fileno())
