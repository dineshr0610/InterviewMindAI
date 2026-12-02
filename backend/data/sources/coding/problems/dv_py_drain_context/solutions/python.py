from contextlib import contextmanager


class DrainTimeoutError(Exception):
    pass


@contextmanager
def drained(lb, instance, sleep, timeout, poll):
    was_member = lb.in_rotation(instance)
    if was_member:
        lb.remove(instance)
    try:
        waited = 0
        while lb.active_connections(instance) > 0:
            if waited + poll > timeout:
                raise DrainTimeoutError(f"{instance} still has connections after {waited}s")
            sleep(poll)
            waited += poll
        yield waited
    finally:
        if was_member:
            lb.add(instance)
