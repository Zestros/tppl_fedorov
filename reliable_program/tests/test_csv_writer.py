from src.csv_writer import CsvWriter
from src.protocol import ACCEL, TEMP_PRESSURE


def test_saved_counts_only_unique_rows(tmp_path):
    path = tmp_path / "accel.csv"
    output = CsvWriter(str(path), ("timestamp_us", "x", "y", "z"), ACCEL)
    output.put((100, 1, -2, 3))
    output.put((100, 1, -2, 4))
    output.put((101, 1, -2, 3)) 
    output.put((100, 1, -2, 3))
    output.put(None)

    output.write_rows()

    assert output.saved == 3
    assert path.read_text(encoding="utf-8").splitlines() == [
        "timestamp_us,x,y,z",
        "100,1,-2,3",
        "100,1,-2,4",
        "101,1,-2,3",
    ]


def test_temperature_precision_and_signed_zero(tmp_path):
    path = tmp_path / "temp_pressure.csv"
    output = CsvWriter(str(path), ("timestamp_us", "temperature", "pressure"), TEMP_PRESSURE)
    output.put((100, 28.6299991607666, 1039))
    output.put((101, 0.0, 1040))
    output.put((101, -0.0, 1040))
    output.put(None)

    output.write_rows()

    assert output.saved == 2
    assert path.read_text(encoding="utf-8").splitlines() == [
        "timestamp_us,temperature,pressure",
        "100,28.6299991607666,1039",
        "101,0.0,1040",
    ]


def test_empty_queue_leaves_only_header(tmp_path):
    path = tmp_path / "accel.csv"
    output = CsvWriter(str(path), ("timestamp_us", "x", "y", "z"), ACCEL)
    output.put(None)

    output.write_rows()

    assert output.saved == 0
    assert path.read_text(encoding="utf-8").splitlines() == ["timestamp_us,x,y,z"]
