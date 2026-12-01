"""Class and methods to decode SSTV signal"""

import traceback
from typing import List, Optional, Tuple

import numpy as np
import soundfile
from PIL import Image, ImageFilter
from scipy.fft import next_fast_len
from scipy.signal import butter, hilbert, oaconvolve, sosfiltfilt
from scipy.signal.windows import hann

from . import spec
from .common import log_message

# Полоса демодулятора: синхро 1200, VIS 1100–1300, изображение 1500–2300 Гц.
# Шум ЧМ-приёмника за её краями и есть «снег» при оценке по пику БПФ. Фильтр
# пологий намеренно: крутой звенит на скачках частоты до 2 мс и портит края
# развёртки, а шума пропускает столько же — замерено на реальном проходе.
DEMOD_BAND = (800.0, 2700.0)
# Ниже порога — только синхроимпульс: изображение не опускается ниже 1500 Гц
SYNC_THRESHOLD = 1350.0
# Окно поиска синхроимпульса строки вокруг ожидаемого положения, с
SYNC_SEARCH = 0.020
# Сглаживание по шуму. Шум меряется окном NOISE_PROBE внутри синхроимпульсов
# (влезает в синхро любого режима) и падает примерно как 1/длина окна —
# замерено на реальном проходе. Окно растягивается, пока шум не опустится до
# NOISE_TARGET Гц (ступень яркости — 3.14 Гц), но не короче MIN_WINDOW_PX
# пикселя и не длиннее MAX_WINDOW.
NOISE_PROBE = 0.001
NOISE_TARGET = 10.0
MIN_WINDOW_PX = 1.5
MAX_WINDOW = 0.008
# Шум выше этого (в окне NOISE_PROBE) — медиана по готовой картинке. Только
# при сильном шуме: медиана стирает линии толщиной в пиксель (испытательная
# таблица m1.ogg — 42 Гц, реальные проходы 57172 — 64 и 83 Гц).
MEDIAN_NOISE = 50.0
# Края развёртки, с, в которые ещё доходит переходный процесс фильтра от
# соседнего синхро или разделителя: крайние пиксели берут значение изнутри
# (замер: на чистом сигнале без этого до 60 ступеней ошибки в последних пикселях)
EDGE_GUARD = 0.0004
# Запасной поиск без заголовка: трансляция, начавшаяся в шуме, VIS не даёт, но
# синхроимпульсы строк идут с периодом режима. Признак синхро (доля отсчётов
# ниже SYNC_THRESHOLD в окне TRAIN_SMOOTH — короче синхро любого режима)
# прореживается до TRAIN_RATE Гц и сворачивается с гребёнкой в TRAIN_LINES
# строк; серия — там, где гребёнка выше среднего по окну на TRAIN_SCORE.
TRAIN_RATE = 1000.0
TRAIN_SMOOTH = 0.004
TRAIN_LINES = 24
TRAIN_SCORE = 0.35
# Частота считается блоками: преобразование Гильберта по всему проходу
# на Raspberry Pi не помещается в память
TRAIN_BLOCK = 20.0
# Строка серии — признак синхро выше TRAIN_HIT в пределах TRAIN_TOLERANCE
# отсчётов от ожидаемого места и ниже него в TRAIN_SIDE секундах по обе
# стороны: импульс, а не полка (биты VIS тоже ниже SYNC_THRESHOLD, но длятся
# 300 мс). Край серии — последняя строка, где из TRAIN_RUN строк подряд синхро
# есть хотя бы в половине; провал сигнала серию не рвёт — фаза держится по
# периоду (замер: проход 3294, одна картинка с тремя провалами).
TRAIN_HIT = 0.5
TRAIN_TOLERANCE = 3
TRAIN_SIDE = 0.015
TRAIN_RUN = 8
# Картинка без заголовка принимается, только если прямая синхро легла хотя бы
# на столько строк и синхро лежат на ней плотно: иначе шум даёт ложные картинки.
# Джиттер настоящих трансляций — 0.1–0.2 мс; случайные «синхро» в окне
# SYNC_SEARCH дают 11 мс и при этом числятся почти на всех строках
# (замер: проход 1546769, 235/240 строк при джиттере 11.8 мс).
MIN_SYNC_LINES = 30
MAX_SYNC_JITTER = 2.0


def calc_lum(freq):
    """Converts SSTV pixel frequency range into 0-255 luminance byte"""
    lum = np.clip(np.rint((np.asarray(freq) - 1500) / 3.1372549), 0, 255)
    return lum.astype(np.uint8)


def barycentric_peak_interp(bins: np.ndarray, x: int) -> float:
    """Interpolate between frequency bins to find x value of peak"""
    y1 = bins[x] if x <= 0 else bins[x-1]
    y3 = bins[x] if x + 1 >= len(bins) else bins[x+1]

    denom = y3 + bins[x] + y1
    if denom == 0:
        return 0.0

    return (y3 - y1) / denom + x


def _smooth(signal: np.ndarray, length: float) -> np.ndarray:
    """Среднее, взвешенное окном Ханна длиной length отсчётов"""
    window = hann(max(1, round(length)) + 2)[1:-1]
    return oaconvolve(signal, (window / window.sum()).astype(np.float32), mode="same")


def _sample(signal: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """Линейная интерполяция signal в дробных отсчётах pos (за краями — край)"""
    i = np.clip(pos.astype(int), 0, len(signal) - 2)
    frac = np.clip(pos - i, 0, 1)
    return signal[i] * (1 - frac) + signal[i + 1] * frac


class SSTVDecoder:
    """Create an SSTV decoder for decoding audio data"""

    MIN_TONE_SNR = 8.0

    def __init__(self, audio_file: str, verbose: bool = False, swap_color: bool = False):
        self.mode = None
        self._audio_file = audio_file
        self._verbose = verbose
        self._swap_color = swap_color # Ручная инверсия фазы цвета

        info = soundfile.info(audio_file)
        self._sample_rate = info.samplerate
        self._samples = None
        self.images: List[Image.Image] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, traceback):
        pass

    def decode(self, skip: float = 0.0) -> Optional[List[Image.Image]]:
        """Attempts to decode the audio data as an SSTV signal."""
        start_frame = round(skip * self._sample_rate)
        # float32 — вдвое меньше памяти: запись прохода длится минутами
        self._samples, _ = soundfile.read(self._audio_file, start=start_frame, dtype="float32")

        if self._samples.ndim > 1:
            self._samples = self._samples.mean(axis=1)

        if self._verbose:
            log_message(f"Loaded audio: {len(self._samples)} samples @ {self._sample_rate}Hz", show=True)

        # (положение в записи, картинка): запасной поиск находит их не по порядку
        found: List[Tuple[float, Image.Image]] = []
        covered: List[Tuple[int, int]] = []
        header_size = round(spec.HDR_SIZE * self._sample_rate)
        search_from = 0

        while True:
            header_end = self._find_header(search_from)
            if header_end is None:
                break

            try:
                self.mode = self._decode_vis(header_end)
            except ValueError as e:
                if self._verbose:
                    log_message(f"False positive header at {header_end/self._sample_rate:.2f}s ignored: {e}", err=True, show=True)
                else:
                    log_message("False header detected, resuming search...", recur=True)

                search_from = header_end + round(spec.VIS_BIT_SIZE * 9 * self._sample_rate)
                continue

            vis_end = header_end + round(spec.VIS_BIT_SIZE * 9 * self._sample_rate)
            image_data = self._decode_image_data(vis_end)
            found.append((vis_end, self._draw_image(image_data)))

            search_from = vis_end + round(self.mode.LINE_COUNT * self.mode.LINE_TIME * self._sample_rate)
            covered.append((header_end - header_size, search_from))

        # Всё, что заголовком не покрыто: трансляции без читаемого VIS
        gap_start = 0
        for start, end in covered + [(len(self._samples), len(self._samples))]:
            for mode, centre, line_count in self._find_trains(gap_start, start):
                self.mode = mode
                image_start = centre - mode.SYNC_PULSE * self._sample_rate / 2
                if mode.CHAN_SYNC > 0:
                    # Обратное к отсчёту первого синхро в _decode_image_data
                    image_start -= (mode.SYNC_PULSE + mode.SEP_PULSE - mode.CHAN_OFFSETS[0]
                                    + mode.LINE_TIME) * self._sample_rate
                image_data = self._decode_image_data(round(image_start))
                at = centre / self._sample_rate
                if self._sync_lines < MIN_SYNC_LINES or not self._sync_jitter <= MAX_SYNC_JITTER:
                    log_message(f"Sync train at {at:.2f}s rejected: {self._sync_lines} sync lines, "
                                f"jitter {self._sync_jitter:.2f} ms", show=True)
                    continue
                log_message(f"Headerless {mode.NAME} image at {at:.2f}s, {line_count} lines", show=True)
                # Строка 0 — первый найденный синхро; ниже конца серии только шум
                found.append((centre, self._draw_image(image_data).crop((0, 0, mode.LINE_WIDTH, line_count))))
            gap_start = end

        if not found:
            log_message("Couldn't find any SSTV signals in the given audio file.", err=True, show=True)
            return None

        return [image for _, image in sorted(found, key=lambda item: item[0])]

    def _sync_track(self, start: int, end: int) -> Tuple[np.ndarray, int]:
        """Признак синхро на отрезке [start, end), прорежённый с шагом step отсчётов"""
        rate = self._sample_rate
        step = max(1, round(rate / TRAIN_RATE))
        block = round(TRAIN_BLOCK * rate) // step * step
        margin = round(0.1 * rate)
        box = round(TRAIN_SMOOTH * rate)
        parts = []
        for block_start in range(start, end, block):
            lo = max(0, block_start - margin)
            hi = min(len(self._samples), block_start + block + margin)
            below = (self._demod(lo, hi) < SYNC_THRESHOLD).astype(np.float32)
            level = oaconvolve(below, np.full(box, 1 / box, dtype=np.float32), mode="same")
            parts.append(level[block_start - lo:min(end, block_start + block) - lo:step])
        return np.concatenate(parts), step

    def _find_trains(self, start: int, end: int) -> List[Tuple[spec.SSTVMode, float, int]]:
        """Серии синхроимпульсов без заголовка на отрезке [start, end).

        Возвращает (режим, середина первого синхро в отсчётах, число строк).
        """
        if end - start < self._sample_rate:
            return []

        track, step = self._sync_track(start, end)
        csum = np.concatenate([[0.0], np.cumsum(track, dtype=np.float64)])
        # По возрастанию периода: гребёнка Robot 72 (300 мс) ложится и на
        # серию Robot 36 (150 мс) — при равном счёте верен короткий период
        modes = sorted(spec.VIS_MAP.values(), key=lambda m: m.LINE_TIME)
        scores = []
        for mode in modes:
            period = mode.LINE_TIME * self._sample_rate / step
            nodes = np.rint(np.arange(TRAIN_LINES) * period).astype(int)
            span = nodes[-1] + 1
            count = len(track) - span
            if count <= 0:
                scores.append(None)
                continue
            comb = sum(track[node:node + count] for node in nodes) / TRAIN_LINES
            scores.append((comb - (csum[span:span + count] - csum[:count]) / span, period, span))

        trains = []
        while True:
            peaks = [float(score[0].max()) if score else -np.inf for score in scores]
            best = max(peaks)
            if best < TRAIN_SCORE:
                break
            index = next(i for i, peak in enumerate(peaks) if peak >= 0.8 * best)
            mode = modes[index]
            score, period, span = scores[index]
            at = int(np.argmax(score))

            side = round(TRAIN_SIDE * self._sample_rate / step)
            first, last = self._train_extent(track, at, period, mode.LINE_COUNT, side)
            line_count = min(mode.LINE_COUNT, round((last - first) / period) + 1)
            trains.append((mode, start + first * step, line_count))

            # Занятое серией (и окна гребёнки, которые на неё заходят) больше не ищется
            busy_to = round(max(at, last) + period) + 1
            for other in scores:
                if other:
                    other[0][max(0, min(at, round(first)) - other[2]):busy_to] = -np.inf

        return trains

    @staticmethod
    def _train_extent(track: np.ndarray, at: int, period: float, max_lines: int, side: int) -> Tuple[float, float]:
        """Первый и последний синхро серии, идущей через отсчёт at признака track.

        Вперёд — до max_lines строк, назад — на остаток: картинка не длиннее режима.
        """
        def walk(direction: int, budget: int) -> float:
            pos = edge = float(at)
            hits = [True] * TRAIN_RUN
            for _ in range(budget):
                centre = round(pos + direction * period)
                lo, hi = max(0, centre - TRAIN_TOLERANCE), min(len(track), centre + TRAIN_TOLERANCE + 1)
                if lo >= hi:
                    break
                peak = lo + int(np.argmax(track[lo:hi]))
                hit = bool(track[peak] > TRAIN_HIT
                           and track[max(0, peak - side)] < TRAIN_HIT
                           and track[min(len(track) - 1, peak + side)] < TRAIN_HIT)
                # Шаг ведётся по найденному синхро: уход часов не накапливается
                pos = float(peak) if hit else pos + direction * period
                hits = hits[1:] + [hit]
                if hit and sum(hits) >= TRAIN_RUN / 2:
                    edge = pos
            return edge

        last = walk(+1, max_lines - 1)
        first = walk(-1, max_lines - 1 - round((last - at) / period))
        return first, last

    def _analyze_fft(self, data: np.ndarray) -> Tuple[float, float]:
        """Finds peak frequency AND calculates Signal-to-Noise Ratio (SNR)"""
        windowed_data = data * hann(len(data))
        fft = np.abs(np.fft.rfft(windowed_data))

        x = np.argmax(fft)
        peak_val = fft[x]
        mean_val = np.mean(fft)
        snr = peak_val / (mean_val + 1e-7)

        peak_freq = barycentric_peak_interp(fft, x)
        freq = peak_freq * self._sample_rate / len(windowed_data)

        return freq, snr

    def _find_header(self, search_from: int) -> Optional[int]:
        """Finds the approx sample of the end of the calibration header"""
        header_size = round(spec.HDR_SIZE * self._sample_rate)
        window_size = round(spec.HDR_WINDOW_SIZE * self._sample_rate)

        off_l1_end = window_size
        off_brk_start = round(spec.BREAK_OFFSET * self._sample_rate)
        off_brk_end = off_brk_start + window_size
        off_l2_start = round(spec.LEADER_OFFSET * self._sample_rate)
        off_l2_end = off_l2_start + window_size
        off_vis_start = round(spec.VIS_START_OFFSET * self._sample_rate)
        off_vis_end = off_vis_start + window_size

        coarse_jump = round(0.100 * self._sample_rate)

        for coarse_sample in range(search_from, len(self._samples) - header_size, coarse_jump):
            coarse_section = self._samples[coarse_sample:coarse_sample + window_size]
            if len(coarse_section) < window_size:
                continue

            f_coarse, snr_coarse = self._analyze_fft(coarse_section)

            if not (snr_coarse > self.MIN_TONE_SNR and abs(f_coarse - 1900) < 50):
                if not self._verbose and coarse_sample % (coarse_jump * 256) == 0:
                    log_message(f"Searching for calibration header... {coarse_sample/self._sample_rate:.1f}s", recur=True)
                continue

            if self._verbose:
                log_message(f"Coarse hit at {coarse_sample/self._sample_rate:.2f}s. Starting fine search...", show=True)

            fine_start = max(search_from, coarse_sample - round(0.300 * self._sample_rate))
            fine_end = min(len(self._samples) - header_size, coarse_sample + round(0.050 * self._sample_rate))
            fine_jump = round(0.002 * self._sample_rate)

            for current_sample in range(fine_start, fine_end, fine_jump):
                search_area = self._samples[current_sample:current_sample + header_size]
                if len(search_area) < header_size: continue

                f_l1, snr_l1 = self._analyze_fft(search_area[:off_l1_end])
                if not (snr_l1 > self.MIN_TONE_SNR and abs(f_l1 - 1900) < 50): continue

                f_brk, snr_brk = self._analyze_fft(search_area[off_brk_start:off_brk_end])
                if not (snr_brk > self.MIN_TONE_SNR and abs(f_brk - 1200) < 50): continue

                f_l2, snr_l2 = self._analyze_fft(search_area[off_l2_start:off_l2_end])
                if not (snr_l2 > self.MIN_TONE_SNR and abs(f_l2 - 1900) < 50): continue

                f_vis, snr_vis = self._analyze_fft(search_area[off_vis_start:off_vis_end])
                if not (snr_vis > self.MIN_TONE_SNR and abs(f_vis - 1200) < 50): continue

                log_message(f"Header candidate found @ {current_sample/self._sample_rate:.2f}s.", show=True)
                return current_sample + header_size

        return None

    def _decode_vis(self, vis_start: int):
        """Decodes the vis from the audio data and returns the SSTV mode"""
        bit_size = round(spec.VIS_BIT_SIZE * self._sample_rate)
        vis_bits = []

        for bit_idx in range(8):
            bit_offset = vis_start + bit_idx * bit_size
            section = self._samples[bit_offset:bit_offset+bit_size]
            freq, snr = self._analyze_fft(section)

            if abs(freq - 1100) > 200 and abs(freq - 1300) > 200:
                raise ValueError(f"Bit {bit_idx} has invalid freq {freq:.1f} Hz (noise).")

            bit = int(freq <= 1200)
            vis_bits.append(bit)

        parity = sum(vis_bits) % 2 == 0
        if not parity:
            raise ValueError(f"Invalid parity bit. Bits: {vis_bits}")

        vis_value = 0
        for bit in vis_bits[-2::-1]:
            vis_value = (vis_value << 1) | bit

        if vis_value not in spec.VIS_MAP:
            raise ValueError(f"Unsupported VIS code: {vis_value}")

        mode = spec.VIS_MAP[vis_value]
        log_message(f"Detected SSTV mode {mode.NAME}", show=True)
        return mode

    def _demod(self, start: int, end: int) -> np.ndarray:
        """Мгновенная частота сигнала на отрезке [start, end), Гц"""
        sos = butter(1, DEMOD_BAND, btype="bandpass", fs=self._sample_rate, output="sos")
        band = sosfiltfilt(sos, self._samples[start:end]).astype(np.float32)
        analytic = hilbert(band, next_fast_len(len(band)))[:len(band)]
        freq = np.angle(analytic[1:] * np.conj(analytic[:-1])) * (self._sample_rate / (2 * np.pi))
        return np.append(freq, freq[-1])

    def _decode_image_data(self, image_start: int) -> np.ndarray:
        """Decodes image from the transmission section of an sstv signal"""
        mode = self.mode
        rate = self._sample_rate
        height, channels, width = mode.LINE_COUNT, mode.CHAN_COUNT, mode.LINE_WIDTH
        image_data = np.zeros((height, channels, width), dtype=np.uint8)
        self._color_phase_flipped = self._swap_color
        self._noisy = False

        # Середина синхроимпульса строки 0. У Scottie после VIS идёт стартовый
        # синхро, затем G и B строки 0, и только потом её синхро перед R.
        line_len = mode.LINE_TIME * rate
        sync_len = mode.SYNC_PULSE * rate
        first = image_start + sync_len / 2
        if mode.CHAN_SYNC > 0:
            first += (mode.SYNC_PULSE + mode.SEP_PULSE - mode.CHAN_OFFSETS[0] + mode.LINE_TIME) * rate

        # Частота — только на этом изображении, с запасом под края фильтра.
        # Отсчёт от конца VIS, а не от синхро: у Scottie G и B строки 0 идут до него.
        margin = round(0.1 * rate)
        seg_start = max(0, image_start - margin)
        seg_end = min(len(self._samples), round(first + height * line_len) + margin)
        if seg_end - seg_start < line_len:
            log_message("Reached end of audio before image data.", err=True, show=True)
            self._sync_lines = 0
            return image_data
        freq = self._demod(seg_start, seg_end)
        first -= seg_start

        # Синхро строки — максимум доли «частота ниже порога» за длину импульса
        sync_level = oaconvolve((freq < SYNC_THRESHOLD).astype(np.float32),
                                np.full(round(sync_len), 1 / round(sync_len)), mode="same")
        lines = np.arange(height)
        centres = first + lines * line_len
        levels = np.zeros(height)
        search = round(SYNC_SEARCH * rate)
        for n in lines:
            lo = max(0, round(centres[n]) - search)
            hi = min(len(sync_level), round(centres[n]) + search)
            if lo < hi:
                peak = lo + int(np.argmax(sync_level[lo:hi]))
                centres[n], levels[n] = peak, sync_level[peak]

        # Одна прямая на все строки: синхро в шуме не сбивает строку, а дрейф
        # часов передатчика и SDR правится наклоном. Прежний поиск от строки к
        # строке давал джиттер и пропуски строк с переворотом цвета.
        clear = levels > 0.5
        inliers = clear
        fit = np.array([line_len, first])
        for _ in range(4):
            if inliers.sum() < 10:
                break
            candidate = np.polyfit(lines[inliers], centres[inliers], 1)
            # Уход периода на процент — не часы, а ложные синхро
            if abs(candidate[0] / line_len - 1) > 0.01:
                break
            fit = candidate
            resid = np.abs(centres - np.polyval(fit, lines))
            inliers = clear & (resid <= 5 * np.median(resid[inliers]) + 1)
        self._sync_lines = int(inliers.sum())
        scale_t = fit[0] / line_len
        sync_centre = np.polyval(fit, lines)
        sync_start = sync_centre - sync_len * scale_t / 2

        # Шум частоты — разброс внутри синхроимпульсов, где истина 1200 Гц.
        # По нему выбирается окно: чистый сигнал остаётся резким, шумный — без снега.
        # ponytail: одно окно на изображение; по строкам — если сигнал замирает посреди картинки
        probe = NOISE_PROBE * rate
        spread = max(0.0, (sync_len - probe) / 2 * 0.8)
        probes = (sync_centre[inliers][:, None] + np.linspace(-spread, spread, 5)).ravel()
        noise = np.inf
        if probes.size:
            values = _sample(_smooth(freq, probe), probes)
            noise = 1.4826 * np.median(np.abs(values - np.median(values)))
        window = min(NOISE_PROBE * noise / NOISE_TARGET, MAX_WINDOW)
        self._noisy = noise > MEDIAN_NOISE

        # Пиксель — частота, сглаженная окном и взятая в центре пикселя
        guard = EDGE_GUARD * rate * scale_t
        last_pos = np.zeros(height)
        for chan in range(channels):
            pixel_time = mode.PIXEL_TIME
            if mode.HAS_HALF_SCAN and chan > 0:
                pixel_time = mode.HALF_PIXEL_TIME
            # Каналы до синхро (G и B у Scottie) — часть строки, чей синхро впереди
            offset = mode.CHAN_OFFSETS[chan] - (mode.LINE_TIME if chan < mode.CHAN_SYNC else 0)
            starts = sync_start + offset * rate * scale_t
            scan = width * pixel_time * rate * scale_t
            # Окно не выходит за развёртку канала: иначе на краях в пиксель
            # подмешиваются синхро и разделители — зелёная полоса по краю
            mask = np.zeros(len(freq), dtype=np.float32)
            for s in starts:
                mask[max(0, round(s + guard)):max(0, round(s + scan - guard))] = 1
            length = max(MIN_WINDOW_PX * pixel_time, window) * rate
            level = _smooth(freq * mask, length) / np.maximum(_smooth(mask, length), 1e-3)
            pos = starts[:, None] + (np.arange(width) + 0.5) * pixel_time * rate * scale_t
            pos = np.clip(pos, starts[:, None] + guard, starts[:, None] + scan - guard)
            last_pos = np.maximum(last_pos, pos[:, -1])
            image_data[:, chan, :] = calc_lum(_sample(level, pos))

        lost = last_pos >= len(freq) - 1
        if lost.any():
            image_data[lost] = 0
            log_message("Reached end of audio whilst decoding.", show=True)

        if mode.HAS_ALT_SCAN:
            # Robot 36: разделитель после Y называет цветоразностный сигнал
            # строки — 1500 Гц у R-Y, 2300 Гц у B-Y. Голосование по всем
            # строкам надёжнее счёта строк от VIS.
            sep_start = sync_start + (mode.CHAN_OFFSETS[0] + mode.SCAN_TIME) * rate * scale_t
            sep_len = mode.SEP_PULSE * rate * scale_t
            usable = inliers & (sep_start + sep_len < len(freq))
            if usable.any():
                odd = np.array([np.median(freq[round(s + sep_len / 4):round(s + sep_len * 3 / 4)]) > 1900
                                for s in sep_start[usable]])
                mismatch = np.mean(odd != (lines[usable] % 2 == 1)) > 0.5
                self._color_phase_flipped = self._swap_color != mismatch

        resid = (centres - sync_centre)[inliers]
        jitter = resid.std() / rate * 1e3 if resid.size else float("nan")
        self._sync_jitter = jitter
        log_message(f"Sync: {int(inliers.sum())}/{height} lines, drift {(scale_t - 1) * 1e6:+.0f} ppm, "
                    f"jitter {jitter:.2f} ms, noise {noise:.0f} Hz, "
                    f"window {max(MIN_WINDOW_PX * mode.PIXEL_TIME, window) * 1e3:.2f} ms", show=True)
        return image_data

    def _draw_image(self, image_data: np.ndarray) -> Image.Image:
        """Renders the image from the decoded sstv signal"""
        height, channels, width = image_data.shape
        img_arr = np.zeros((height, width, 3), dtype=np.uint8)

        log_message("Drawing image data...", show=True)

        if channels == 2 and self.mode.HAS_ALT_SCAN:
            if self.mode.COLOR == spec.COL_FMT.YUV:
                Y = image_data[:, 0, :]
                C = image_data[:, 1, :]

                # Применяем вычисленную фазу цвета
                for y in range(height):
                    odd_line = y % 2
                    if not self._color_phase_flipped:
                        Cb_idx = y - odd_line + 1
                        Cr_idx = y - odd_line
                    else:
                        Cb_idx = y - odd_line
                        Cr_idx = y - odd_line + 1

                    Cb_idx = min(Cb_idx, height - 1)
                    Cr_idx = min(Cr_idx, height - 1)

                    img_arr[y, :, 0] = Y[y, :]
                    img_arr[y, :, 1] = C[Cb_idx, :]
                    img_arr[y, :, 2] = C[Cr_idx, :]

                image = Image.fromarray(img_arr, "YCbCr")

        elif channels == 3:
            if self.mode.COLOR == spec.COL_FMT.GBR:
                img_arr[:, :, 0] = image_data[:, 2, :]
                img_arr[:, :, 1] = image_data[:, 0, :]
                img_arr[:, :, 2] = image_data[:, 1, :]
            elif self.mode.COLOR == spec.COL_FMT.YUV:
                img_arr[:, :, 0] = image_data[:, 0, :]
                img_arr[:, :, 1] = image_data[:, 2, :]
                img_arr[:, :, 2] = image_data[:, 1, :]
            elif self.mode.COLOR == spec.COL_FMT.RGB:
                img_arr[:, :, 0] = image_data[:, 0, :]
                img_arr[:, :, 1] = image_data[:, 1, :]
                img_arr[:, :, 2] = image_data[:, 2, :]

            image = Image.fromarray(img_arr, "RGB" if self.mode.COLOR != spec.COL_FMT.YUV else "YCbCr")
        else:
            image = Image.fromarray(img_arr, "RGB")

        if self._noisy:
            # Шум после сглаживания вдоль строки остаётся построчными штрихами.
            # Медиана 3×3 гасит их в яркости; цвет глаз различает хуже — ему 5×5.
            y, cb, cr = image.convert("YCbCr").split()
            image = Image.merge("YCbCr", (y.filter(ImageFilter.MedianFilter(3)),
                                          cb.filter(ImageFilter.MedianFilter(5)),
                                          cr.filter(ImageFilter.MedianFilter(5))))

        if image.mode != "RGB":
            image = image.convert("RGB")

        log_message("...Done!", show=True)
        return image
