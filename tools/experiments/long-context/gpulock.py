"""One GPU job at a time across processes (Windows), for the long-context unit's experiments.

Several scripts share one 16 GB GPU. Wrap any block that loads a model onto the GPU:

    from gpulock import gpu
    with gpu('measuring-long-context-use'):
        model = AutoModelForCausalLM.from_pretrained(...).to('cuda')
        ...                      # free the model (del, torch.cuda.empty_cache()) before leaving the block

The lock is an exclusive byte-range lock (msvcrt.locking) on a file outside the Dropbox folder, so it is released
when the holding process exits, even after a crash. Waiting prints one line a minute naming the holder.
"""
import contextlib
import msvcrt
import os
import time
from pathlib import Path

LOCK = Path(os.environ.get('GPU_LOCK', Path.home() / 'venvs' / 'long-context' / 'gpu.lock'))


@contextlib.contextmanager
def gpu(who):
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    holder = LOCK.with_suffix('.holder')
    f = open(LOCK, 'a+b')
    waited = 0.0
    try:
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if waited % 60 < 5:
                    try:
                        name = holder.read_text(encoding='utf-8')
                    except OSError:
                        name = '?'
                    print(f'gpu lock: waiting for {name} ({waited:.0f} s)', flush=True)
                time.sleep(5)
                waited += 5
        holder.write_text(f'{who} (pid {os.getpid()})', encoding='utf-8')
        yield
    finally:
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        f.close()
