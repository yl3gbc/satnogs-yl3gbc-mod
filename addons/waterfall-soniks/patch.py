

# --- waterfall-soniks: scale, contrast and colours as in the SONIKS client ---
import matplotlib.colors as _mcolors

_SONIKS_GAMMA = 1.4
_SONIKS_MIN_RANGE_DB = 20.0
_SONIKS_THRESHOLD = -200.0
_SONIKS_MIN_VALID = 100


def _soniks_range(spec):
    flat = spec[np.isfinite(spec) & (spec > _SONIKS_THRESHOLD)]
    if flat.size <= _SONIKS_MIN_VALID:
        return -110.0, -50.0
    valid = flat.copy()
    for _ in range(3):
        med = float(np.median(valid))
        mad = float(np.median(np.abs(valid - med))) * 1.4826
        if mad <= 0:
            break
        clip = np.abs(valid - med) < 3.0 * mad
        if np.sum(clip) < 5:
            break
        valid = valid[clip]
    if valid.size > 5:
        noise = float(np.mean(valid))
        noise_std = float(np.std(valid))
    else:
        noise = float(np.median(flat))
        noise_std = max(float(np.std(flat)), 10.0)
    vmin = noise - 0.5 * noise_std
    vmax = max(float(np.percentile(flat, 99.5)), noise + 1.5 * noise_std)
    if vmax <= vmin:
        vmin = float(np.percentile(flat, 1.0))
        vmax = float(np.percentile(flat, 99.0))
    vmax = max(vmax, vmin + _SONIKS_MIN_RANGE_DB)
    return vmin, vmax


def _soniks_plot(self, figure_path, vmin=None, vmax=None):
    tmin = np.min(self.data['data']['tabs'] / 1000000.0)
    tmax = np.max(self.data['data']['tabs'] / 1000000.0)
    fmin = np.min(self.data['freq'] / 1000.0)
    fmax = np.max(self.data['freq'] / 1000.0)
    t_ref = datetime.strptime(self.metadata['timestamp'], '%Y-%m-%dT%H:%M:%S.%fZ')
    dt_min = t_ref + timedelta(seconds=tmin)
    dt_max = t_ref + timedelta(seconds=tmax)

    spec = self.data['data']['spec'].copy()
    center = spec.shape[1] // 2
    if spec.shape[1] >= 5:
        for dr in (-1, 0, 1):
            spec[:, center + dr] = (spec[:, center - 2] + spec[:, center + 2]) / 2.0

    if vmin is None or vmax is None:
        vmin, vmax = _soniks_range(spec)
    norm = _mcolors.PowerNorm(gamma=_SONIKS_GAMMA, vmin=vmin, vmax=vmax, clip=True)

    fig = plt.figure(figsize=FIGSIZE)
    gs = GridSpec(**GRIDSPEC)
    axis = fig.add_subplot(gs[0])
    axis_cbar = fig.add_subplot(gs[1])
    im = axis.imshow(spec, origin='lower', aspect='auto', interpolation='antialiased',
                     extent=[fmin, fmax, date2num(dt_min), date2num(dt_max)],
                     norm=norm, cmap='jet')
    axis.yaxis_date()
    axis.yaxis.set_major_locator(mdates.MinuteLocator(interval=1))
    axis.yaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    axis2 = axis.twinx()
    axis2.set_ylim(tmin, tmax)
    axis.set_xlabel('Frequency (kHz)')
    axis.set_ylabel('Time (UTC)')
    axis2.set_ylabel('Time (seconds)')
    cbar = plt.colorbar(im, aspect=50, cax=axis_cbar)
    cbar.set_label('Power (dB)')

    dat_metadata = {key: str(value) for key, value in self.metadata.items()}
    plot_metadata = {
        'figsize': FIGSIZE,
        'gridspec': GRIDSPEC,
        'xlim_kHz': [round(val, 6) for val in axis.get_xlim()],
        'ylim_s': [round(val, 6) for val in axis2.get_ylim()],
        'ylim_num': [round(val, 6) for val in axis.get_ylim()],
    }
    fig.savefig(figure_path, metadata={
        'satnogs:wf-dat': json.dumps(dat_metadata),
        'satnogs:wf-plot': json.dumps(plot_metadata),
    })
    plt.close()


Waterfall.plot = _soniks_plot
