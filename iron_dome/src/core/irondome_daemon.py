#!/usr/bin/env python3

##########
# Import #
##########

import signal
import daemon
import _io

from pathlib import Path
from queue import Queue
import threading

from ..monitors.file_monitor import FileMonitor
from ..monitors.entropy_monitor import EntropyMonitor
from .logger import Logger

###########
# Program #
###########

#import threading
#import math
#from collections import Counter
#
#class EntropyMonitor(threading.Thread):
#
#    def __init__(self, event_queue, stop_event):
#        super().__init__(daemon=True)
#        self.event_queue = event_queue
#        self.stop_event = stop_event
#        self.entropy_history = {}
#
#    def calculate_entropy(self, path):
#        try:
#            with open(path, "rb") as file:
#                data = file.read(1024 * 1024)
#
#            if not data:
#                return 0.0
#
#            counts = Counter(data)
#            length = len(data)
#
#            entropy = 0.0
#
#            for count in counts.values():
#                probability = count / length
#                entropy -= probability * math.log2(probability)
#
#            return entropy
#
#        except (OSError, PermissionError):
#            return None
#
#    def run(self):
#        while not self.stop_event.is_set():
#
#            try:
#                path = self.event_queue.get(timeout=1)
#
#                try:
#                    entropy = self.calculate_entropy(path)
#
#                    if entropy is not None:
#                        previous = self.entropy_history.get(path)
#
#                        if previous is not None:
#                            difference = entropy - previous
#                            print(path, difference)
#
#                        self.entropy_history[path] = entropy
#
#                finally:
#                    self.event_queue.task_done()
#
#            except Exception:
#                continue
#
#
#
#
#import threading
#from queue import Queue
#
#from monitors.entropy_monitor import EntropyMonitor
#
#def main():
#
#    file_queue = Queue(maxsize=10000)
#    stop_event = threading.Event()
#
#    entropy_monitor = EntropyMonitor(
#        file_queue,
#        stop_event
#    )
#
#    entropy_monitor.start()
#
#    # Démarrage des autres monitors ici
#
#    try:
#        while True:
#            stop_event.wait(1)
#
#    except KeyboardInterrupt:
#        stop_event.set()
#
#    entropy_monitor.join(timeout=5)
#
#
#if __name__ == "__main__":
#    main()

class IronDomeDaemon:

    def __init__(self, paths: list[Path], daemon_context: daemon.daemon.DaemonContext, log_file_fd: _io.TextIOWrapper, log_file: str):
        self.paths = paths
        self.daemon_context = daemon_context
        self.log_file_fd = log_file_fd
        self.log_file = log_file
        self.logger_handler = None
        self.logger = None
        self.event_queue = Queue(maxsize=10000)
        self.analysis_queue = Queue(maxsize=10000)
        self.shutdown_event = threading.Event()

    def stop(self, signum, frame):
        self.shutdown_event.set()

    def start(self):
        with self.daemon_context:
            try:
                self.logger_handler = Logger(self.log_file)
                self.logger = self.logger_handler.setup()

                self.logger.info("daemon is up")

                signal.signal(signal.SIGTERM, self.stop)
                signal.signal(signal.SIGINT, self.stop)

                entropy_monitor = EntropyMonitor(self.event_queue, self.analysis_queue, self.logger, self.shutdown_event)
                #self.logger.error(entropy_monitor)
                entropy_monitor.start()

                file_monitor = FileMonitor(self.paths, self.logger, self.event_queue, self.analysis_queue)
                file_monitor.setup()
                file_monitor.start()

                self.shutdown_event.wait()

            except Exception as e:
                self.logger.error(e)

            finally:
                self.shutdown(file_monitor, entropy_monitor)

    # il faut creer dune fonction qui boucle sur la creation des threads, puis apres mettre un wait , puis join

    def shutdown(self, file_monitor, entropy_monitor):
            entropy_monitor.shutdown()
            file_monitor.shutdown()
            self.logger.info("daemon is down")
            self.logger_handler.shutdown()
            self.log_file_fd.close()
