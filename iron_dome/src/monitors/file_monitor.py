#!/usr/bin/env python3

#Détecter les créations, suppressions et modifications de fichiers

##########
# Import #
##########

import logging

from pathlib import Path
from watchdog.observers import Observer

from .file_monitor_event_handler import FileMonitorEventHandler

###########
# Program #
###########

class FileMonitor():

    def __init__(self, paths: list[Path], logger: logging.Logger, event_queue, analysis_queue):
        self.paths = paths
        self.logger = logger
        self.observer = Observer()
        self.event_queue = event_queue
        self.analysis_queue = analysis_queue
        
    def setup(self):
        event_handler = FileMonitorEventHandler(self.logger, self.event_queue, self.analysis_queue)

        for path in self.paths:
            if path.is_dir():
                self.observer.schedule(event_handler, path, recursive=True)
            elif path.is_file():
                self.observer.schedule(event_handler, path, recursive=False)

        return self.observer

    def start(self):
        self.observer.start()
        self.logger.info("file monitor is up")

    def shutdown(self):
        self.observer.stop()
        self.observer.join()
        self.logger.info("file monitor is down")
