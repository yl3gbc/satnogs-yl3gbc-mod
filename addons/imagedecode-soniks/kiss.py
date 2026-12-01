"""Разбор KISS gr_satellites: кадры и метки времени.

Общий для ``grsat.py`` (кадры уходят на портал) и ``imagedecode.py`` (кадры
собираются в изображение). Раньше разбор был скопирован в оба файла и
разошёлся по обработке кадров, пришедших до первой метки времени.

Разбор строки отделён от чтения: ``grsat.py`` читает и KISS-файл целиком
после прохода, и поток ``--kiss_server`` по кускам во время прохода.

Отдельный модуль, а не метод ``imagedecode``, потому что импорт декодера
изображений в ``grsat.py`` намеренно необязателен, а разбор KISS лежит на пути
выгрузки кадров на портал.
"""

from datetime import UTC, datetime, timedelta
from struct import unpack

FEND = b"\xc0"

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def split_frames(buffer):
    """Разрезать буфер по FEND: законченные строки и незаконченный хвост."""
    *rows, rest = buffer.split(FEND)
    return rows, rest


def decode_row(row, ts):
    """Разобрать строку между двумя FEND.

    Возвращает пару «метка времени для следующих кадров, кадр или ``None``».

    Экранирование снимается со всей строки до проверки: gr_satellites
    экранирует и кадр метки (``pdu_to_kiss.create_timestamp`` идёт через
    ``kiss_escape``). Раньше длина проверялась на экранированных байтах, и
    метка, в миллисекундах которой встретился 0xC0 или 0xDB, пропускалась —
    кадр получал время предыдущего.
    """
    row = row.replace(b"\xdb\xdc", b"\xc0").replace(b"\xdb\xdd", b"\xdb")
    if len(row) == 9 and row[0] == 9:  # кадр метки времени
        return _EPOCH + timedelta(seconds=unpack(">Q", row[1:])[0] / 1000), None
    if len(row) > 0 and row[0] == 0:  # кадр данных
        return ts, row[1:]
    return ts, None


def parse_kiss_frames(infile, default_ts):
    """Выдать пары «метка времени, кадр» из открытого в бинарном режиме файла.

    ``default_ts`` достаётся кадрам, пришедшим до первой метки времени.
    """
    ts = default_ts
    for row in infile.read().split(FEND):
        ts, frame = decode_row(row, ts)
        if frame is not None:
            yield ts, frame
