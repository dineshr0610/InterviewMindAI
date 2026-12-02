def parse_record(record):
    """Given and correct: returns an int, raises ValueError for malformed text, TypeError for non-strings."""
    if not isinstance(record, str):
        raise TypeError(f"record must be a string, got {type(record).__name__}")
    return int(record.strip())


def import_batch(records, sink):
    values = []
    skipped = 0
    sink.open()
    try:
        for record in records:
            try:
                values.append(parse_record(record))
            except ValueError:
                skipped += 1
        sink.write(values)
        return {"written": len(values), "skipped": skipped}
    finally:
        sink.close()
