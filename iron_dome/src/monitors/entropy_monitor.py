#!/usr/bin/env python3

##########
# Import #
##########

import threading
from queue import Empty
from collections import Counter
from math import log2

from ..core.timestamp import timestamp

###########
# Program #
###########

class EntropyMonitor(threading.Thread):

    def __init__(self, event_queue, analysis_queue, logger, shutdown_event):
        super().__init__(daemon=False)
        self.event_queue = event_queue
        self.analysis_queue = analysis_queue
        self.logger = logger
        self.shutdown_event = shutdown_event
        self.file_entropies = {}
        self.chunk_size = 64 * 1024

    def run(self):

        self.logger.info("entropy monitor is up")

        while not self.shutdown_event.is_set():

            try:
                event = self.event_queue.get(timeout=0.5)

                try:
                    self.process_event(event)

                except Exception as e:
                    self.logger.error(e)

                finally:
                    self.event_queue.task_done()

            except Empty:
                continue
            except Exception as e:
                self.logger.error(e)

    def shutdown(self):
        self.join()
        self.logger.info("entropy monitor is down")

    def calculate_entropy(self, path):
        try:
            with open(path, 'rb') as f:
                chunk_counter = Counter()

                while True:
                    chunk = f.read(self.chunk_size)

                    if not chunk:
                        break

                    chunk_counter.update(chunk)

            total_octet = sum(chunk_counter.values())

            if total_octet == 0:
                return 0.0
            
            return -sum((value / total_octet) * log2(value / total_octet) for value in chunk_counter.values())

        except Exception as e:
            self.logger.error(e)
            return None

    def register_file(self, path):
        if path not in self.file_entropies:
            entropy = self.calculate_entropy(path)
            if entropy is not None:
                self.file_entropies[path] = entropy

    def update_file(self, src_path, dest_path):
        if src_path in self.file_entropies:
            self.file_entropies[dest_path] = self.file_entropies.pop(src_path)
        else:
            self.register_file(dest_path)

    def update_entropy(self, path):
        if path in self.file_entropies:
            old_entropy = self.file_entropies[path]
            new_entropy = self.calculate_entropy(path)

            if new_entropy is None:
                return

            entropy_variation = new_entropy - old_entropy

            self.file_entropies[path] = new_entropy

            self.analysis_queue.put_nowait({
                'type': 'entropy_change',
                'path': path,
                'old_entropy': old_entropy,
                'new_entropy': new_entropy,
                'variation': entropy_variation
            })

    def remove_file(self, path):
        if path in self.file_entropies:
            self.file_entropies.pop(path)

    def process_event(self, event):
        if event['event'].event_type == 'created':
            self.logger.error('created')
            self.register_file(event['event'].src_path)
            self.logger.error(self.file_entropies)
        elif event['event'].event_type == 'deleted':
            self.logger.error('deleted')
            self.remove_file(event['event'].src_path)
            self.logger.error(self.file_entropies)
        elif event['event'].event_type == 'modified':
            self.logger.error('modified')
            self.update_entropy(event['event'].src_path)
            self.logger.error(self.file_entropies)
        elif event['event'].event_type == 'moved':
            self.logger.error('moved')
            self.update_file(event['event'].src_path, event['event'].dest_path)
            self.logger.error(self.file_entropies)
        elif event['event'].event_type == 'opened':
            self.logger.error('opened')
            self.register_file(event['event'].src_path)
            self.logger.error(self.file_entropies)
