def exited(pid):
    from os import waitpid, WNOHANG
    try:
        return waitpid(pid, WNOHANG)[0] != 0
    except ChildProcessError:
        return True
def interrupt_and_wait(pid, timeout=30):
    from time import monotonic, sleep
    kill(pid, signal.SIGINT)
    end = monotonic() + timeout
    while not exited(pid) and monotonic() < end:
        sleep(0.2)
    return exited(pid)
def interrupt_gr_satellites(grsat):
    with open(grsat.pid_file, encoding='utf-8') as pf:
        done = interrupt_and_wait(int(pf.readline()))
    LOGGER.info('gr_satellites exited after SIGINT: %s', done)
    if done:
        unlink(grsat.pid_file)
def flushing_stop(grsat):
    try:
        interrupt_gr_satellites(grsat)
    except (ValueError, OSError) as e:
        LOGGER.info('gr_satellites not interrupted: %s', e)
    old_stop(grsat)
old_stop, GrSat.stop_gr_satellites = GrSat.stop_gr_satellites, flushing_stop
