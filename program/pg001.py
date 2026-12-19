import multiprocessing
import time

TARGET_CPU = 0.80
INTERVAL = 1.0

def cpu_worker():
    count = 0

    while True:
        window_start = time.monotonic()
        cpu_start = time.process_time()

        while time.process_time() - cpu_start < TARGET_CPU * INTERVAL:
            count = (count * 31 + 7) % 1000000007

        remaining = INTERVAL - (time.monotonic() - window_start)

        if remaining > 0:
            time.sleep(remaining)

if __name__ == "__main__":
    cpu_count = multiprocessing.cpu_count()

    print(f"CPU cores: {cpu_count}", flush=True)
    print(f"Target CPU usage: {TARGET_CPU * 100:.0f}% per core", flush=True)

    processes = []

    for _ in range(cpu_count):
        p = multiprocessing.Process(target=cpu_worker)
        p.start()
        processes.append(p)

    for p in processes:
        p.join()
