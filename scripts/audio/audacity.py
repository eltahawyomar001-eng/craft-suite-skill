"""Audacity from code: the finishing stage of the audio pipeline.

Edit, balance, clean and export through Audacity's own engine, driven by its
scripting module (mod-script-pipe). Audacity 3.7 (not 4.x: 4.x has no
scripting) at ~/craft-suite/apps/audacity, installed by install-audio.sh.

    from audacity import Audacity
    with Audacity() as a:                       # starts it hidden if needed
        a.open('take.wav')                       # replaces whatever was loaded
        a.do('HighPassFilter: frequency=90 rolloff=dB12')
        a.do('LoudnessNormalization: LUFSLevel=-18 NormalizeTo=0 StereoIndependent=0 DualMono=1')
        a.fade(in_s=0.004, out_s=0.12)
        a.export('final.wav', channels=1)
    a.commands()                                  # every scripting command + params (JSON)

`python3 audacity.py doc` prints the live command reference (parameter names
come from Audacity itself — e.g. Normalize takes ApplyVolume, not ApplyGain);
`process` runs a chain on a file:  audacity.py process in.wav out.wav "Normalize: PeakLevel=-1" …

How mod-script-pipe behaves (read from its source, 3.7.9), and why the client
looks the way it does:
- the server opens the two FIFOs once and serves ONE client until that client
  closes; then it removes them and stops. A second client needs a fresh
  Audacity, so start() restarts it when the FIFOs are gone;
- a command runs against the *active project*; until the project window exists
  (2-5 s after launch) every reply is an empty line. The client polls a
  harmless command until a real reply comes back;
- replies end with "BatchCommand finished: OK|Failed!" and a blank line. All
  reads are non-blocking with timeouts, so a stuck Audacity never hangs a job.
"""
from __future__ import annotations

import errno
import json
import os
import select
import subprocess
import time

APP = os.path.expanduser('~/craft-suite/apps/audacity/Audacity.app')
MODULE = os.path.join(APP, 'Contents/modules/mod-script-pipe.so')
CFG_DIR = os.path.expanduser('~/Library/Application Support/audacity')
CFG = os.path.join(CFG_DIR, 'audacity.cfg')
UID = os.getuid()
TO = f'/tmp/audacity_script_pipe.to.{UID}'
FROM = f'/tmp/audacity_script_pipe.from.{UID}'


def ensure_config() -> None:
    """Enable mod-script-pipe and keep start-up quiet, without disturbing any
    other setting already there."""
    os.makedirs(CFG_DIR, exist_ok=True)
    # Audacity trusts a module only when its recorded date matches the file's
    # modification time (local, ISO 'YYYY-MM-DDTHH:MM:SS'); otherwise it marks
    # it new (4) and waits on a dialog that is invisible when it runs hidden.
    stamp = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(os.path.getmtime(MODULE)))
    want = {
        'Module': {'mod-script-pipe': '1'},
        'ModulePath': {'mod-script-pipe': MODULE},
        'ModuleDateTime': {'mod-script-pipe': stamp},
        'GUI': {'ShowSplashScreen': '0'},
        'Update': {'DefaultUpdatesChecking': '0', 'UpdateNoticeShown': '1'},
        'Warnings': {'FirstProjectSave': '0', 'MixMono': '0', 'MixStereo': '0'},
    }
    sections: dict[str, dict[str, str]] = {'': {}}
    order: list[str] = ['']
    cur = ''
    if os.path.isfile(CFG):
        for line in open(CFG, encoding='utf-8', errors='replace').read().splitlines():
            if line.startswith('[') and line.endswith(']'):
                cur = line[1:-1]
                if cur not in sections:
                    sections[cur] = {}
                    order.append(cur)
            elif '=' in line:
                k, v = line.split('=', 1)
                sections[cur][k] = v
    for sec, kv in want.items():
        if sec not in sections:
            sections[sec] = {}
            order.append(sec)
        sections[sec].update(kv)
    with open(CFG, 'w', encoding='utf-8') as f:
        for sec in order:
            if sec:
                f.write(f'[{sec}]\n')
            for k, v in sections[sec].items():
                f.write(f'{k}={v}\n')


def running() -> bool:
    return subprocess.run(['pgrep', '-x', 'Audacity'], capture_output=True).returncode == 0


def quit_app() -> None:
    """Close Audacity without its save prompts (nothing of value lives in it:
    every result is exported)."""
    subprocess.run(['pkill', '-x', 'Audacity'], capture_output=True)
    for _ in range(50):
        if not running():
            break
        time.sleep(0.1)


def start() -> None:
    """Launch Audacity hidden with the script pipe enabled (restarting it when
    its one-client pipe server has already been used)."""
    if running() and os.path.exists(TO) and os.path.exists(FROM):
        return
    quit_app()
    ensure_config()
    subprocess.run(['open', '-g', '-j', '-a', APP], check=True)


class Audacity:
    def __init__(self, autostart: bool = True, quit_after: bool = False, ready_timeout: float = 40):
        self.quit_after = quit_after
        if autostart:
            start()
        t0 = time.time()
        while True:
            try:
                self._w = os.open(TO, os.O_WRONLY | os.O_NONBLOCK)
                break
            except OSError as e:
                if e.errno not in (errno.ENXIO, errno.ENOENT) or time.time() - t0 > ready_timeout:
                    raise TimeoutError(f'Audacity script pipe not available ({e})') from e
                time.sleep(0.2)
        self._r = os.open(FROM, os.O_RDONLY | os.O_NONBLOCK)
        while not self._send('Help: Command=Help', 5).strip():
            if time.time() - t0 > ready_timeout:
                raise TimeoutError('Audacity never reported a project ready for commands')
            time.sleep(0.4)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        for fd in (getattr(self, '_w', None), getattr(self, '_r', None)):
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
        self._w = self._r = None
        if self.quit_after:
            quit_app()

    def _send(self, command: str, timeout: float) -> str:
        os.write(self._w, command.encode('utf-8') + b'\n')
        buf = b''
        t0 = time.time()
        while time.time() - t0 < timeout:
            r, _, _ = select.select([self._r], [], [], 0.2)
            if not r:
                continue
            try:
                chunk = os.read(self._r, 1 << 16)
            except BlockingIOError:
                continue
            buf += chunk
            if buf == b'\n' or (b'BatchCommand finished' in buf and buf.endswith(b'\n\n')):
                break
        return buf.decode('utf-8', errors='replace')

    def do(self, command: str, check: bool = True, timeout: float = 120) -> str:
        """Send one scripting command ('Name: key=value …'); return its reply."""
        reply = self._send(command, timeout)
        if check and 'BatchCommand finished: OK' not in reply:
            raise RuntimeError(f'{command!r} failed:\n{reply.strip() or "(no reply)"}')
        return reply

    # ------------------------------------------------------------ helpers

    def info(self, type_: str):
        """GetInfo as JSON: Commands, Menus, Preferences, Tracks, Clips, Envelopes, Labels, Boxes."""
        raw = self.do(f'GetInfo: Type={type_} Format=JSON')
        return json.loads(raw.split('BatchCommand finished:')[0])

    def commands(self) -> list:
        return self.info('Commands')

    def clear(self) -> None:
        """Empty the project (keeps the window; no save prompt)."""
        self.do('SelectAll:', check=False)
        self.do('RemoveTracks:', check=False)

    def open(self, path: str, rate: int | None = None) -> None:
        """Load one file as the whole project. The project rate (which Export2
        uses) is set to the file's own rate unless `rate` says otherwise;
        Audacity would otherwise keep its default 44.1 kHz."""
        self.clear()
        self.do(f'Import2: Filename="{os.path.abspath(path)}"')
        if rate is None:
            probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                                    'stream=sample_rate', '-of', 'csv=p=0', os.path.abspath(path)],
                                   capture_output=True, text=True)
            rate = int(probe.stdout.strip() or 0) or None
        if rate:
            self.do(f'SetProject: Rate={rate}')
        self.do('SelectAll:')

    def tracks(self) -> list:
        return self.info('Tracks')

    def duration(self) -> float:
        return max((t.get('end', 0) for t in self.tracks()), default=0.0)

    def select(self, start: float, end: float) -> None:
        self.do(f'SelectTime: Start={start} End={end} RelativeTo=ProjectStart')
        self.do('SelectTracks: Track=0 TrackCount=100 Mode=Set')

    def fade(self, in_s: float = 0.0, out_s: float = 0.0) -> None:
        end = self.duration()
        if in_s > 0:
            self.select(0, min(in_s, end))
            self.do('FadeIn:')
        if out_s > 0:
            self.select(max(0, end - out_s), end)
            self.do('FadeOut:')
        self.do('SelectAll:')

    def export(self, path: str, channels: int = 1) -> str:
        path = os.path.abspath(path)
        self.do('SelectAll:')
        self.do(f'Export2: Filename="{path}" NumChannels={channels}')
        return path


def process(src: str, dst: str, chain: list[str], channels: int = 1, fade_in: float = 0, fade_out: float = 0) -> str:
    with Audacity() as a:
        a.open(src)
        for c in chain:
            a.do(c)
            a.do('SelectAll:')
        if fade_in or fade_out:
            a.fade(fade_in, fade_out)
        return a.export(dst, channels=channels)


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'doc':
        with Audacity() as a:
            for c in sorted(a.commands(), key=lambda c: c['id']):
                params = ', '.join(f"{p['key']}={p.get('default', '')}" + (f" ({'|'.join(map(str, p['enum']))})" if p.get('enum') else '')
                                   for p in c.get('params', []))
                print(f"- {c['id']}: {c.get('name', '')}" + (f' — {params}' if params else ''))
    elif len(sys.argv) > 3 and sys.argv[1] == 'process':
        # process IN OUT [--channels N] [--fade-in S] [--fade-out S] "Command: k=v" …
        rest, opts = sys.argv[4:], {'--channels': 1, '--fade-in': 0.0, '--fade-out': 0.0}
        while rest and rest[0] in opts:
            opts[rest[0]] = type(opts[rest[0]])(rest[1])
            rest = rest[2:]
        print(process(sys.argv[2], sys.argv[3], rest, channels=opts['--channels'],
                      fade_in=opts['--fade-in'], fade_out=opts['--fade-out']))
    elif len(sys.argv) > 1 and sys.argv[1] == 'quit':
        quit_app()
    else:
        print(__doc__)
