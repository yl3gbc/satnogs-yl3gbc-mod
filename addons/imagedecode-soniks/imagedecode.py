"""Сборка изображений из телеметрических кадров gr_satellites.

Декодер выбирается по NORAD; каждый объявляет свой ``supported_norad``.
Вызывается из ``GrSatellites.stop()`` по kiss-файлу прохода и руками:
``python3 -m soniks_client.decoders.imagedecode <кадры> <norad> [префикс]``.
"""

import logging
import subprocess
from datetime import UTC, datetime
from io import BytesIO
from os import getenv, path
from pathlib import Path
from sys import argv

from soniks_client.decoders.kiss import parse_kiss_frames
from soniks_client.decoders.ssdv import DECODED, TIMEOUT

# basicConfig — только в __main__: как модуль пакета он пишет в логгер клиента,
# и настройка корневого логгера на импорте перебивала бы его конфигурацию.
LOGGER = logging.getLogger("imagedecode")


class ImageDecode:
    def __init__(self, frame_file=None, norad_id=None, image_file=None):
        self.frame_file = frame_file
        try:
            self.norad_id = int(norad_id)
        except (ValueError, TypeError):
            self.norad_id = None
        self.image_file = image_file
        self.frames = []
        self.imagedata = [BytesIO()]
        if frame_file is None:
            self.image_name = ""
            self.image_ts = ""
        elif image_file is None:
            self.image_name = path.splitext(frame_file)[0]
            self.image_ts = ""
        else:
            self.image_name = image_file
            self.image_ts = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H-%M-%S")
        self.image_ext = ".jpg"
        if self.norad_id is not None:
            # Единственная точка входа во все семь декодеров. Битый кадр даёт
            # ValueError из int(..., 16) — наружу он улетал в
            # grsat.stop_gr_satellites и обрывал остаток постобработки.
            try:
                self.main()
            except Exception:
                LOGGER.exception(
                    "Декодер изображений для спутника %s завершился с ошибкой",
                    self.norad_id,
                )

    def main(self):
        LOGGER.info(f"Поиск декодера изображений для спутника {self.norad_id}")
        if self.norad_id in StratosatDecode.supported_norad:  # Geoscan-Edelveis, StratoSat
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер StratosatDecode")
            StratosatDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in GeoscanDecode.supported_norad:  # Geoscan
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер GeoscanDecode")
            GeoscanDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in Cas5aDecode.supported_norad:  # CAS-5A
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер Cas5aDecode")
            Cas5aDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in SputnixDecode.supported_norad:  # Sputnix
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер SputnixDecode")
            SputnixDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in MarinaDecode.supported_norad:  # Marina
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер MarinaDecode")
            MarinaDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in Lucky7Decode.supported_norad:  # Lucky-7
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер Lucky7Decode")
            Lucky7Decode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in SharjahsatDecode.supported_norad:  # Sharjahsat-1
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер SharjahsatDecode")
            SharjahsatDecode(self.frame_file, self.norad_id, self.image_file)
        elif self.norad_id in By70Decode.supported_norad:  # BY70-4
            LOGGER.info(f"Для спутника {self.norad_id} найден декодер By70Decode")
            By70Decode(self.frame_file, self.norad_id, self.image_file)
        else:
            LOGGER.debug(f"Декодер изображений для спутника {self.norad_id} не найден")

    def parse_file(self):
        try:
            with open(self.frame_file) as f:
                return self.parse_hex_file(f)
        except UnicodeDecodeError:
            with open(self.frame_file, "rb") as f:
                return self.parse_kiss_file(f)

    def parse_hex_file(self, hex_file):
        self.frames = []
        for row in hex_file:
            if "|" not in row:
                LOGGER.debug("Bad hex file row, missing '|' separator")
                continue
            data = row.split("|")
            if len(data) == 2 or len(data) == 4:  # satnogs db export old/new
                self.frames.append(
                    (
                        datetime.strptime(
                            data[0].strip(), "%Y-%m-%d %H:%M:%S"
                        ).replace(tzinfo=UTC),
                        data[1].strip(),
                    )
                )
            elif len(data) == 3:  # getkiss+
                self.frames.append(
                    (
                        datetime.strptime(
                            data[0].strip(), "%Y-%m-%d %H:%M:%S.%f"
                        ).replace(tzinfo=UTC),
                        data[2].strip(),
                    )
                )
            else:
                LOGGER.debug("Unknown hex line format")

    def parse_kiss_file(self, infile):
        # Кадры до первой метки времени получают самую раннюю, чтобы не
        # всплывать вперёд при сортировке по времени.
        self.frames = [
            (ts, frame.hex())
            for ts, frame in parse_kiss_frames(infile, datetime.min.replace(tzinfo=UTC))
        ]

    @staticmethod
    def _assemble_chunks(chunks):
        """Собрать изображение из чанков «смещение → данные».

        Смещения нормируются по минимальному: передача может начаться не с
        нулевого адреса, если начало сеанса не поймано.
        """
        img_io = BytesIO()
        base_offset = min(chunks)
        for offset, data in chunks.items():
            img_io.seek(offset - base_offset)
            img_io.write(data)
        return img_io

    def write_image(self, image_count: int = 1):
        if self.imagedata[0].getbuffer().nbytes == 0:
            LOGGER.warning(f"В данном наблюдении не было передачи изображения {self.frame_file}")
            return
        for image in range(image_count):
            image_file = f"{self.image_name}{self.image_ts}_{image}{self.image_ext}"
            LOGGER.info(f"Запись изображения в {image_file}")
            with open(image_file, "wb") as f:
                f.write(self.imagedata[image].getbuffer())


class StratosatDecode(ImageDecode):
    supported_norad = [53385, 57167]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def _scan_image_starts(self):
        """Первый проход: метки времени начал изображений и команды съёмки.

        Возвращает ``(images_ts, images_cmd_hr, images_cmd_lr)``.
        """
        images_ts = []
        images_cmd_hr = []
        images_cmd_lr = []
        for ts, row in self.frames:  # find number of images received
            if len(row) != 128:
                continue
            if row[0:6].upper() != "02003E":
                continue
            if row[16:22].upper() == "FFD8FF":
                images_ts.append(ts)
            if (
                len(images_ts) == len(images_cmd_hr) + 1
                and row[16:30].upper() == "02110311003F00"
            ):
                images_cmd_hr.append(row[30:46])
            elif (
                len(images_ts) > len(images_cmd_hr)
                and row[16:30].upper() == "02110311003F00"
            ):
                for _i in range(len(images_ts) - len(images_cmd_hr)):
                    images_cmd_hr.append(row[30:46])
            if (
                len(images_ts) == len(images_cmd_lr) + 1
                and row[60:74].upper() == "02110311003F00"
            ):
                images_cmd_lr.append(row[74:90])
            elif (
                len(images_ts) > len(images_cmd_lr)
                and row[60:74].upper() == "02110311003F00"
            ):
                for _i in range(len(images_ts) - len(images_cmd_lr)):
                    images_cmd_lr.append(row[74:90])
        return images_ts, images_cmd_hr, images_cmd_lr

    def main(self):
        self.parse_file()
        images_ts, images_cmd_hr, images_cmd_lr = self._scan_image_starts()
        offset = 0
        hr = False
        image_count = 0
        self.imagedata.append(BytesIO())
        for ts, row in self.frames:
            if image_count >= len(images_ts):
                continue
            if len(row) != 128:
                continue
            if row[0:6].upper() != "02003E":
                continue
            if (
                row[16:22].upper() == "FFD8FF"
            ):  # find start frame, memory offset, detect lr/hr
                if images_ts[image_count] == ts:
                    offset = int((row[14:16] + row[12:14] + row[10:12]), 16)
                    hr = row[6:10].upper() == "2098"
                elif (
                    hr and images_cmd_hr[image_count] == images_cmd_hr[image_count + 1]
                ) or (
                    not hr
                    and images_cmd_lr[image_count] == images_cmd_lr[image_count + 1]
                ):
                    continue
                else:
                    image_count += 1
                    self.imagedata.append(BytesIO())
                    self.imagedata[image_count].seek(0)
                    self.imagedata[image_count].truncate()
            addr = int((row[14:16] + row[12:14] + row[10:12]), 16) - offset
            dlen = (int(row[4:6], 16) + 2) * 2
            payload = row[16:dlen]
            if addr >= 0:
                self.imagedata[image_count].seek(addr)
                self.imagedata[image_count].write(bytes.fromhex(payload))
        self.write_image(image_count + 1)


class GeoscanDecode(ImageDecode):
    supported_norad = [61746, 61749, 61757, 61782, 61785,
                       64878, 64879, 64880, 64881, 64890,
                       64891, 64892, 64893, 64894, 67284]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def main(self):
        self.parse_file()
        packet_length = 72
        header_length = 5
        image_count = -1
        image_nums = []
        for _ts, row in self.frames:
            if len(row) != packet_length*2: # check if packet length is right
                continue
            if row[header_length*2:header_length*2+8].upper() != "316F6B6F": # check if not tlm
                continue
            image_num = int((row[header_length*2+16+2:header_length*2+16+4] + row[header_length*2+16:header_length*2+16+2]), 16)
            if image_count < 0 or image_num not in image_nums: #first image
                image_count += 1
                self.imagedata.append(BytesIO())
                self.imagedata[image_count].seek(0)
                self.imagedata[image_count].truncate()
                image_nums.append(image_num)
            if image_count >= 0 and image_num in image_nums: #data of known image
                addr = int((row[header_length*2+8+6:header_length*2+8+8] + row[header_length*2+8+4:header_length*2+8+6] +
                            row[header_length*2+8+2:header_length*2+8+4] + row[header_length*2+8:header_length*2+8+2]), 16)
                payload = row[header_length*2+16+4:packet_length*2-6]
                if addr >= 0:
                    self.imagedata[image_nums.index(image_num)].seek(addr)
                    self.imagedata[image_nums.index(image_num)].write(bytes.fromhex(payload))
        self.write_image(len(image_nums))


class Cas5aDecode(ImageDecode):
    supported_norad = [54684]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def main(self):
        self.parse_file()
        for num_images, pid in enumerate(set(self.get_photo_ids())):
            self.parse_frames(pid)
            self.image_ext = f"_{num_images}.jpg"
            self.write_image()

    def parse_frames(self, pid):
        self.imagedata[0].seek(0)
        self.imagedata[0].truncate()
        dlen = 240  # assumed maxed out frames to multiply by sequence number
        hlen = 32  # header length
        for _ts, row in self.frames:
            if len(row) < 64:
                continue
            if pid != row[46:64] or int(row[32:34], 16) != 3:
                continue
            ftot = int(row[34:38], 16)
            fseq = int(row[38:42], 16)
            flen = int(row[42:46], 16) * 2 + hlen
            if fseq <= ftot and flen <= len(row):
                self.imagedata[0].seek((fseq - 1) * dlen)
                self.imagedata[0].write(bytes.fromhex(row[64:flen]))

    def get_photo_ids(self):
        pids = set()
        for _ts, row in self.frames:
            if len(row) < 64:
                continue
            if (
                int(row[32:34], 16) != 3
                or int(row[46:48], 16) < 22  # year
                or int(row[46:48], 16) > 25  # year
                or int(row[48:50], 16) > 12  # month
                or int(row[50:52], 16) > 31  # day
                or int(row[52:54], 16) > 24  # hour
                or int(row[54:56], 16) > 60  # minute
                or int(row[56:58], 16) > 60  # second
            ):  # sanity check
                continue
            pids.add(row[46:64])
        return pids


class SputnixDecode(ImageDecode):
    supported_norad = [
        53382,
        53384,
        57172,
        57180,
        57182,
        57187,
        57189,
        57190,
        57203,
        57217,
        61762,
        61772,
        67287,
        67290,
        67291,
    ]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    # Сообщения USP, которые несут передачу файла
    FILETRANSFER_MSGS = (0x0C20, 0x0C24, 0x0C2B)

    @classmethod
    def _find_usp_offset(cls, row_bytes):
        """Смещение заголовка USP в кадре, ``-1`` если его там нет.

        Данные приходят либо обёрнутыми в AX.25, либо сырым USP.
        """
        # Случай 1: Данные обернуты в AX.25
        scan_idx = 0
        while scan_idx + 6 < len(row_bytes) and scan_idx < 70:
            if row_bytes[scan_idx + 6] & 0x01:  # Бит конца адреса AX.25
                pid_idx = scan_idx + 7 + 1  # Пропускаем конец адреса и Control байт
                if pid_idx < len(row_bytes) and row_bytes[pid_idx] == 0xF0:
                    usp_idx = pid_idx + 1
                    if usp_idx + 8 <= len(row_bytes):
                        msg = int.from_bytes(row_bytes[usp_idx:usp_idx + 2], "little")
                        size = int.from_bytes(row_bytes[usp_idx + 6:usp_idx + 8], "little")
                        if (
                            msg in cls.FILETRANSFER_MSGS
                            and usp_idx + 8 + size <= len(row_bytes)
                        ):
                            return usp_idx
                break  # Конец адреса достигнут
            scan_idx += 7

        # Случай 2: Сырые данные USP (без заголовка AX.25)
        if len(row_bytes) >= 8:
            msg = int.from_bytes(row_bytes[0:2], "little")
            if msg in cls.FILETRANSFER_MSGS:
                size = int.from_bytes(row_bytes[6:8], "little")
                if 8 + size <= len(row_bytes):
                    return 0

        return -1

    def main(self):
        self.parse_file()
        self.imagedata = []
        image_count = 0

        sessions = {}  # (сеанс связи, имя файла, поколение) -> сессия
        current_key = None
        current_fn = None
        pass_no = 0
        last_ts = None

        # Протокол последовательный: имя файла приходит в FILETRANSFER_INIT до своих
        # данных. В выгрузках сети кадры лежат не по времени, поэтому сортируем
        self.frames.sort(key=lambda frame: frame[0])

        for ts, row in self.frames:
            # Выгрузка может содержать несколько сеансов связи, между ними передачи
            # начинаются заново. datetime.min означает «время неизвестно» — не делим по нему
            if (
                last_ts is not None
                and datetime.min.replace(tzinfo=UTC) not in (ts, last_ts)
                and (ts - last_ts).total_seconds() > 1200
            ):
                pass_no += 1
                current_key = None
                current_fn = None
            last_ts = ts

            if len(row) < 16:
                continue

            try:
                row_bytes = bytes.fromhex(row)
            except ValueError:
                continue

            usp_idx = self._find_usp_offset(row_bytes)
            if usp_idx == -1:
                continue

            msg = int.from_bytes(row_bytes[usp_idx:usp_idx+2], 'little')
            size = int.from_bytes(row_bytes[usp_idx+6:usp_idx+8], 'little')
            payload = row_bytes[usp_idx+8:usp_idx+8+size]

            if msg == 0x0C20 and len(payload) > 10:  # FILETRANSFER_INIT
                current_fn = payload[10:].split(b'\x00')[0].decode('utf-8', errors='ignore')

            elif msg == 0x0C24 and len(payload) >= 5:  # FILETRANSFER_DATA
                offset = int.from_bytes(payload[1:5], 'little')
                data = payload[5:]

                # Передача идентифицируется именем файла из FILETRANSFER_INIT.
                # Если по занятому смещению пришли другие данные, значит спутник
                # перезаписал файл и передаёт уже следующий снимок под тем же именем —
                # заводим новое поколение
                if current_key is None or current_key[1] != current_fn:
                    current_key = (pass_no, current_fn, 0)
                if sessions.get(current_key, {}).get(offset, data) != data:
                    current_key = (pass_no, current_fn, current_key[2] + 1)

                sessions.setdefault(current_key, {})[offset] = data

        # Сборка изображений из полученных чанков
        for chunks in sessions.values():
            if not chunks:
                continue

            img_io = self._assemble_chunks(chunks)
            if img_io.getbuffer().nbytes > 0:
                self.imagedata.append(img_io)
                image_count += 1

        if image_count == 0:
            self.imagedata.append(BytesIO())

        self.write_image(max(1, image_count))


class MarinaDecode(ImageDecode):
    supported_norad = [69920]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    @staticmethod
    def cbor_uint(data, i):
        """Читает CBOR unsigned int / длину, возвращает (значение, индекс после него)"""
        arg = data[i] & 0x1F
        if arg < 24:
            return arg, i + 1
        size = {24: 1, 25: 2, 26: 4, 27: 8}.get(arg)
        if size is None or i + 1 + size > len(data):
            return None, i
        return int.from_bytes(data[i + 1:i + 1 + size], "big"), i + 1 + size

    def main(self):
        self.parse_file()
        self.imagedata = []
        image_count = 0

        images = {}

        for _ts, row in self.frames:
            try:
                row_bytes = bytes.fromhex(row)
            except ValueError:
                continue

            # 4 байта заголовка канала, затем CBOR array(4): [id uint64, offset, data, crc]
            if len(row_bytes) < 20 or row_bytes[4:6] != b"\x84\x1b":
                continue

            offset, idx = self.cbor_uint(row_bytes, 14)  # смещение чанка в файле
            if offset is None or idx >= len(row_bytes):
                continue
            if row_bytes[idx] & 0xE0 != 0x40:  # CBOR byte string
                continue
            size, idx = self.cbor_uint(row_bytes, idx)
            if size is None or idx + size > len(row_bytes):
                continue
            data = row_bytes[idx:idx + size]

            # Младшие 4 бита идентификатора — счётчик повторной передачи файла,
            # он меняется внутри одной передачи, поэтому в ключ не входит
            image_id = int.from_bytes(row_bytes[6:14], "big") >> 4
            image = images.setdefault(image_id, {})
            image[offset] = data

        # Один файл спутник может слать в нескольких сессиях с разными id
        # (наблюдение 3819: два id, общие чанки побитово равны) — сливаем
        # группы, у которых совпадают данные на общих смещениях.
        merged = []
        for image_id, chunks in images.items():
            for group in merged:
                common = chunks.keys() & group["chunks"].keys()
                if common and all(chunks[o] == group["chunks"][o] for o in common):
                    LOGGER.info(
                        f"Сессии {group['id']:#x} и {image_id:#x} — один файл, объединяю"
                    )
                    group["chunks"].update(chunks)
                    break
            else:
                merged.append({"id": image_id, "chunks": chunks})

        # Сборка изображений из полученных чанков
        for group in merged:
            image_id, chunks = group["id"], group["chunks"]
            if min(chunks) != 0:
                LOGGER.warning(
                    f"Изображение {image_id:#x}: начало файла не принято, "
                    f"{len(chunks)} фрагментов со смещения {min(chunks)} — не пишу"
                )
                continue
            img_io = self._assemble_chunks(chunks)

            if img_io.getbuffer().nbytes > 0:
                expected = max(chunks) // 128 + 1
                LOGGER.info(
                    f"Изображение {image_id:#x}: получено {len(chunks)} из {expected} "
                    f"фрагментов ({100 * len(chunks) // expected}%)"
                )
                self.imagedata.append(img_io)
                image_count += 1

        if image_count == 0:
            self.imagedata.append(BytesIO())

        self.write_image(max(1, image_count))


class Lucky7Decode(ImageDecode):  # WIP
    supported_norad = [44406]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def main(self):
        self.parse_file()
        for num_images, pid in enumerate(set(self.get_packet_ids())):
            self.parse_frames(pid)
            self.image_ext = f"_{num_images}.jpg"
            self.write_image()

    def get_packet_ids(self):
        pids = []
        offset = 49152  # 0xC000
        for _ts, row in self.frames:
            if len(row) < 70:
                continue
            oid = int(row[0:2], 16)
            obc = int(row[2:6], 16)
            packets = int(row[10:14], 16)
            if (oid == 128 or oid == 0) and obc >= offset:
                pids.append(packets)
        return pids

    def parse_frames(self, pid):
        offset = 49152  # 0xC000
        for _ts, row in self.frames:
            if len(row) < 70:
                continue
            oid = int(row[0:2], 16)
            obc = int(row[2:6], 16)
            # mcu = int(row[6:10], 16)
            packets = int(row[10:14], 16)
            payload = row[14:70]
            # print(f'ID {oid:4}, OBC {obc:5}, MCU {mcu:5}, packets {packets:5}: {row[0:14]} {payload}')
            if (oid == 128 or oid == 0) and obc >= offset and packets == pid:
                self.imagedata[0].seek((obc - offset) * 28)
                self.imagedata[0].write(bytes.fromhex(payload))


class SharjahsatDecode(ImageDecode):  # WIP
    supported_norad = [55104]

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def main(self):
        self.parse_file()
        self.imagedata[0].seek(0)
        self.imagedata[0].truncate()
        lastframe = 0
        dsize = 246
        for _ts, row in self.frames:
            if len(row) < 64:
                continue
            if "FFD8FF" in row[52:58]:
                lastframe = int(row[46:48] + row[44:46], 16)  # it's actually 32bit
                dsize = int(row[42:44], 16)  # usually 246
                print(f"dsize {dsize}, lastframe {lastframe}")
                break
        for _ts, row in self.frames:
            if len(row) < 64:
                continue
            did = bytes.fromhex(row[32:40])
            dt = row[40:42]
            addr = int(row[46:48] + row[44:46], 16)  # it's actually 32bit
            # header = row[0:52]
            payload = row[52:]
            # print(f'{call} dt:{dt} dl:{dlen} a:{addr} {header} {payload}')
            if did == b"ESER" and dt == "41":
                # if dlen != 246:
                #     print(f"dsize {dlen}, addr {addr}\t{row}")
                self.imagedata[0].seek(dsize * (lastframe - addr))
                self.imagedata[0].write(bytes.fromhex(payload))
        self.write_image()


class By70Decode(ImageDecode):
    """SSDV BY70-4 (Harbin MicroSat, LilacSat): пакеты в кадрах TM VC 1.

    Раскладка — по приёмнику BG7ZDQ ``ASRTU_Series_Receiver``
    (``libs/demod/ssdv_receiver.cpp``): кадр CCSDS в 223 байта, с пятого байта —
    пакет SSDV в режиме DSLWP на 218 байт (номер картинки, номер пакета,
    CRC-32 в конце). Собирает ``ssdv -d -D`` форка daniestevez из образа.
    """

    supported_norad = [100469]
    FRAME_SIZE = 223
    HEADER_SIZE = 5
    SSDV_VC = 1

    def __init__(self, frame_file, norad_id, image_file):
        super().__init__(frame_file, norad_id, image_file)

    def main(self):
        self.parse_file()
        images = {}
        for _ts, row in self.frames:
            frame = bytes.fromhex(row)
            if len(frame) != self.FRAME_SIZE or (frame[1] >> 1) & 7 != self.SSDV_VC:
                continue
            packet = frame[self.HEADER_SIZE:]
            # Повтор пакета затирает сам себя: ключ — его номер.
            images.setdefault(packet[0], {})[packet[1:3]] = packet
        if not images:
            LOGGER.info(f"Пакетов SSDV в {self.frame_file} нет")
            return
        for image_id, packets in sorted(images.items()):
            image = f"{self.image_name}{self.image_ts}_{image_id}{self.image_ext}"
            # Не ``data_``: такой файл уехал бы на портал кадром.
            source = f"{path.dirname(image)}/ssdv_{path.basename(image)}.ssdv"
            with open(source, "wb") as f:
                f.write(b"".join(packets[key] for key in sorted(packets)))
            try:
                result = subprocess.run(
                    ["ssdv", "-d", "-D", source, image],
                    capture_output=True, timeout=TIMEOUT, check=False,
                )
            finally:
                Path(source).unlink()
            decoded = DECODED.search(result.stderr)
            # Ни одного пакета с верным CRC — картинки нет, мусор на портал не шлём.
            if result.returncode or (decoded and int(decoded[1]) == 0):
                Path(image).unlink(missing_ok=True)
                LOGGER.warning(
                    f"Картинка {image_id}: ssdv код {result.returncode}, "
                    f"{result.stderr.decode(errors='replace').strip()[-300:]}"
                )
                continue
            LOGGER.info(
                f"Запись изображения в {image} "
                f"({decoded[1].decode() if decoded else '?'} из {len(packets)} пакетов)"
            )


if __name__ == "__main__":
    # getattr вместо прямой подстановки: неверное значение уровня роняло
    # basicConfig с ValueError прямо на импорте модуля
    _level_name = getenv("LOG__SCRIPT_LEVEL", getenv("LOG__LEVEL", "INFO"))
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=getattr(logging, _level_name.upper(), logging.INFO),
    )
    LOGGER.setLevel(logging.INFO)
    LOGGER.info("Запуск ImageDecode...")
    if len(argv) == 3:
        ImageDecode(argv[1], argv[2])
    elif len(argv) == 4:
        ImageDecode(argv[1], argv[2], argv[3])
    else:
        print(
            f"Usage: {argv[0]} <frame_file> <norad_id> [output_prefix]\n"
            f"Frame file can be KISS, SatNOGS data export or GetKISS+"
        )

