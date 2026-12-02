from contextlib import contextmanager


class Rollback(Exception):
    pass


_depth = {}


@contextmanager
def transaction(db):
    depth = _depth.get(id(db), 0)
    name = "sp%d" % depth
    _depth[id(db)] = depth + 1
    try:
        if depth == 0:
            db.begin()
        else:
            db.savepoint(name)

        def undo():
            if depth == 0:
                db.rollback()
            else:
                db.rollback_to(name)

        try:
            yield db
        except Rollback:
            undo()
            return
        except BaseException:
            undo()
            raise
        if depth == 0:
            try:
                db.commit()
            except BaseException:
                db.rollback()
                raise
        else:
            db.release(name)
    finally:
        if depth == 0:
            _depth.pop(id(db), None)
        else:
            _depth[id(db)] = depth
