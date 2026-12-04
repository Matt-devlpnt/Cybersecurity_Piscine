#!/usr/bin/env python3

##########
# Import #
##########

import threading
import time
import psutil

###########
# Program #
###########

class DiskMonitor(threading.Thread):

    def __init__( self, analysis_queue, logger, shutdown_event, interval=1.0):
        super().__init__(daemon=False)

        self.analysis_queue = analysis_queue
        self.logger = logger
        self.shutdown_event = shutdown_event

        self.interval = interval

        self.process_stats = {}

    def run(self):
        pass

    def shutdown(self):
        pass

    def collect_process_stats(self):
        pass

    def calculate_read_activity(self, pid, current_stats):
        pass

    def process_process(self, process):
        pass
